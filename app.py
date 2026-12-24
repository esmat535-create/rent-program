import streamlit as st
import pandas as pd
from datetime import date, datetime
from dateutil.relativedelta import relativedelta
from supabase import create_client

COMPANY = "مؤسسة سفر مشيلح الشهراني"
st.set_page_config(page_title=COMPANY, layout="wide", initial_sidebar_state="expanded")

SUPABASE_URL = "https://kdixxbsnfbjpmjjsyqfv.supabase.co"
SUPABASE_KEY = "sb_publishable_0IqJKOlJCU5bOZhAk-EbQA_4gmRNiOJ"

@st.cache_resource
def get_supabase():
    return create_client(SUPABASE_URL, SUPABASE_KEY)
supabase = get_supabase()

st.markdown("""
<style>
* { font-family: 'Sakkal Majalla', 'Traditional Arabic', Tahoma, Arial, sans-serif !important; font-size: 16px !important; }
h1 { font-size: 32px !important; } h2 { font-size: 26px !important; } h3 { font-size: 22px !important; }
.stApp { background:#F2F2F5; direction:rtl; text-align:right; }
section[data-testid="stSidebar"] { background:linear-gradient(180deg,#5B2EE5,#4A22C8) !important; direction:rtl; }
section[data-testid="stSidebar"] * { color:white !important; }
section[data-testid="stSidebar"] button { background:rgba(255,255,255,.12) !important; border:none !important; border-radius:12px !important; text-align:right !important; }
.tenant-card { background:white; border-radius:14px; padding:14px 16px; margin-bottom:10px; box-shadow:0 2px 8px rgba(0,0,0,.06); border-right:5px solid #5B2EE5; line-height:1.9; }
.receipt-card { background:white; border-radius:14px; padding:14px 16px; margin-bottom:10px; box-shadow:0 2px 8px rgba(0,0,0,.06); border-right:5px solid #0A9D5A; line-height:1.9; }
.top-card { background:white; border-radius:16px; padding:20px; box-shadow:0 2px 10px rgba(0,0,0,.05); text-align:center; }
.top-card h3 { color:#666; margin:0; } .top-card h1 { color:#5B2EE5; margin:5px 0; }
.table-title { background:#5B2EE5; color:white; padding:12px 16px; border-radius:12px 12px 0 0; font-size:20px !important; font-weight:800; margin-top:20px; }
.table-title-2 { background:#E11D48; color:white; padding:12px 16px; border-radius:12px 12px 0 0; font-size:20px !important; font-weight:800; margin-top:20px; }
.table-title-3 { background:#0A7A3A; color:white; padding:12px 16px; border-radius:12px 12px 0 0; font-size:20px !important; font-weight:800; margin-top:20px; }
</style>
""", unsafe_allow_html=True)

USERS = {"admin": "1234", "safar": "2026"}
if "logged_in" not in st.session_state: st.session_state.logged_in = False
if not st.session_state.logged_in:
    st.markdown(f"<h1 style='text-align:center'>🏠 {COMPANY}</h1><h3 style='text-align:center'>تسجيل الدخول</h3>", unsafe_allow_html=True)
    c1,c2,c3 = st.columns([1,2,1])
    with c2:
        u = st.text_input("👤 اسم المستخدم"); p = st.text_input("🔒 كلمة السر", type="password")
        if st.button("دخول", use_container_width=True):
            if USERS.get(u) == p:
                st.session_state.logged_in=True; st.session_state.username=u; st.rerun()
            else: st.error("اسم المستخدم أو كلمة السر غلط")
    st.stop()

def load(table):
    try:
        r = supabase.table(table).select("*").order("id").execute()
        return r.data or []
    except Exception as e:
        st.error(f"خطأ تحميل {table}: {e}"); return []

tenants = load("tenants")
receipts = load("receipts")

def months_of(t):
    s = str(t.get("type") or "")
    if "ربع" in s or "3" in s: return 3
    if "نصف" in s or "6" in s: return 6
    if "شهري" in s: return 1
    return 12  # تجاري / سنوي

def parse_date(v, default=date(2026,10,1)):
    try: return pd.to_datetime(v).date()
    except: return default

def installments_of(t):
    start = parse_date(t.get("start_date"))
    m = months_of(t)
    total = float(t.get("total") or 0)
    if total == 0: total = float(t.get("rent") or 0) + float(t.get("tax") or 0)
    # total هو قيمة القسط شامل الضريبة، لا يضرب ولا يجمع مرة تانية
    rows, cur = [], start
    for i in range(36):
        rows.append({"num":i+1,"from":cur,"to":cur+relativedelta(months=m)-pd.Timedelta(days=1),"due":cur,"amount":total})
        cur += relativedelta(months=m)
    return rows

def tenant_receipts(tid):
    return [r for r in receipts if str(r.get("tenant_id")) == str(tid)]

def paid_periods(tid):
    return {str(r.get("period_from")) for r in tenant_receipts(tid) if r.get("period_from")}

# حسابات عامة بدون تدبيل
all_inst = []
for t in tenants:
    paid = paid_periods(t["id"])
    # لو سندات قديمة من غير فترة، نعتبر أول أقساط بعددها مدفوعة
    old_count = len([r for r in tenant_receipts(t["id"]) if not r.get("period_from")])
    for idx, ins in enumerate(installments_of(t)):
        is_paid = str(ins["from"]) in paid or idx < old_count
        all_inst.append({**ins, "tenant":t, "paid":is_paid, "remaining":0 if is_paid else ins["amount"]})

today = date.today()
total_paid = sum(float(r.get("amount") or 0) for r in receipts)
due_list = [x for x in all_inst if not x["paid"] and x["due"] >= today]
late_list = [x for x in all_inst if not x["paid"] and x["due"] < today]
total_due = sum(x["remaining"] for x in due_list)
total_late = sum(x["remaining"] for x in late_list)

with st.sidebar:
    st.markdown(f"### 🏠 {COMPANY}")
    st.markdown(f"أهلا بيك: **{st.session_state.get('username','')}**")
    if st.button("🚪 تسجيل خروج", use_container_width=True):
        st.session_state.logged_in=False; st.rerun()
    st.markdown("---")
    for label, key in [("🏠  لوحة التحكم","home"),("👥  المستأجرين","tenants"),("🧾  سند قبض","receipt"),("📄  العقود والأقساط","installments"),("📊  التقارير","reports"),("⚙️  الإعدادات","settings")]:
        if st.button(label, use_container_width=True): st.session_state.page=key
    st.caption("نسخة 2026 - 3 جداول في لوحة التحكم")

if "page" not in st.session_state: st.session_state.page="home"
page = st.session_state.page

if page == "home":
    st.markdown(f"### لوحة التحكم &nbsp; <span style='color:#888'>آخر تحديث {datetime.now().strftime('%d/%m/%Y')}</span>", unsafe_allow_html=True)
    c1,c2,c3 = st.columns(3)
    c1.markdown(f"<div class='top-card'><h3>إجمالي المستحق</h3><h1>{total_due:,.0f} ﷼</h1></div>", unsafe_allow_html=True)
    c2.markdown(f"<div class='top-card'><h3>المحصل</h3><h1>{total_paid:,.0f} ﷼</h1></div>", unsafe_allow_html=True)
    c3.markdown(f"<div class='top-card'><h3>المتأخر</h3><h1>{total_late:,.0f} ﷼</h1></div>", unsafe_allow_html=True)

    st.markdown("<div class='table-title'>📅 جدول 1: الإيجارات المستحقة السداد</div>", unsafe_allow_html=True)
    rows = [{"اسم المستأجر":x["tenant"].get("name"),"العقار":x["tenant"].get("property") or "-","قيمة الإيجار شامل الضريبة":x["amount"],"الفترة من":str(x["from"]),"الفترة إلى":str(x["to"]),"تاريخ الاستحقاق":str(x["due"]),"المتبقي بالأيام":(x["due"]-today).days} for x in sorted(due_list, key=lambda z:z["due"])[:20]]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True) if rows else st.info("لا توجد إيجارات مستحقة قادمة")

    st.markdown("<div class='table-title-2'>⚠️ جدول 2: المستأجرين المتأخرين</div>", unsafe_allow_html=True)
    rows = [{"اسم المستأجر":x["tenant"].get("name"),"العقار":x["tenant"].get("property") or "-","قيمة الإيجار شامل الضريبة":x["amount"],"الفترة من":str(x["from"]),"الفترة إلى":str(x["to"]),"تاريخ الاستحقاق":str(x["due"]),"أيام التأخير":(today-x["due"]).days} for x in sorted(late_list, key=lambda z:z["due"])]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True) if rows else st.info("لا توجد إيجارات متأخرة")

    st.markdown("<div class='table-title-3'>📄 جدول 3: تواريخ انتهاء العقود</div>", unsafe_allow_html=True)
    rows = []
    for t in tenants:
        start = parse_date(t.get("start_date"))
        end = parse_date(t.get("end_date"), start + relativedelta(months=12) - pd.Timedelta(days=1)) if t.get("end_date") else start + relativedelta(months=12) - pd.Timedelta(days=1)
        rows.append({"اسم المستأجر":t.get("name"),"العقار":t.get("property") or "-","قيمة الإيجار شامل الضريبة":t.get("total") or 0,"بداية العقد":str(start),"نهاية العقد":str(end),"المتبقي على نهاية العقد بالأيام":(end-today).days})
    st.dataframe(pd.DataFrame(sorted(rows, key=lambda z:z["نهاية العقد"])), use_container_width=True, hide_index=True) if rows else st.info("لا توجد عقود")

elif page == "tenants":
    st.title("👥 كل المستأجرين")
    with st.form("add_tenant"):
        c1,c2 = st.columns(2)
        name=c1.text_input("الاسم التجاري *"); agent=c2.text_input("المفوض")
        id_number=c1.text_input("الهوية"); phone=c2.text_input("الجوال")
        prop=c1.text_input("العقار / المحل"); rent=c2.number_input("الإيجار", min_value=0.0, step=100.0)
        tax=c1.number_input("الضريبة", min_value=0.0, step=100.0)
        typ=c2.selectbox("نوع السداد", ["شهري","ربع سنوي","نصف سنوي","سنوي"])
        start=c1.date_input("بداية العقد / بداية احتساب الإيجار", value=date(2026,10,1))
        contract_type=c2.selectbox("نوع العقد", ["تجاري","سكني"])
        if st.form_submit_button("💾 حفظ المستأجر"):
            if not name: st.error("اكتب اسم المستأجر")
            else:
                data={"name":name,"agent":agent,"id_number":id_number,"phone":phone,"property":prop,"rent":rent,"tax":tax,"total":rent+tax,"type":typ,"start_date":str(start)}
                try:
                    supabase.table("tenants").insert(data).execute(); st.success("✅ تم الحفظ"); st.rerun()
                except Exception as e: st.error(f"خطأ: {e}")
    st.write("---")
    search = st.text_input("🔍 بحث بالاسم أو العقار")
    for t in tenants:
        if search and search not in str(t.get("name")) and search not in str(t.get("property")): continue
        st.markdown(f"<div class='tenant-card'><b>{t.get('name')}</b> #{t.get('id')} - {t.get('property') or ''}<br>👤 المفوض: {t.get('agent') or '-'} | 🪪 الهوية: {t.get('id_number') or '-'} | 📞 {t.get('phone') or '-'}<br>💰 الإيجار: {float(t.get('rent') or 0):,.0f} | الضريبة: {float(t.get('tax') or 0):,.0f} | الإجمالي: {float(t.get('total') or 0):,.0f} ﷼ | النوع: {t.get('type') or '-'} | بداية العقد: {t.get('start_date') or '-'}</div>", unsafe_allow_html=True)
        b1,b2 = st.columns(2)
        if b2.button("🗑️ حذف المستأجر", key=f"del_t_{t['id']}", use_container_width=True):
            supabase.table("tenants").delete().eq("id", t["id"]).execute(); st.rerun()
    if tenants:
        df=pd.DataFrame([{"الاسم التجاري":t.get("name"),"المفوض":t.get("agent"),"الهوية":t.get("id_number"),"الجوال":t.get("phone"),"العقار":t.get("property"),"الإيجار":t.get("rent"),"الضريبة":t.get("tax"),"الإجمالي":t.get("total"),"النوع":t.get("type"),"بداية العقد":t.get("start_date")} for t in tenants])
        st.dataframe(df, use_container_width=True, hide_index=True)

elif page == "receipt":
    st.title("🧾 سند قبض")
    if not tenants: st.warning("أضف مستأجر أولاً")
    else:
        names=[t["name"] for t in tenants]
        sel=st.selectbox("اختر المستأجر", names)
        t=tenants[names.index(sel)]
        paid=paid_periods(t["id"])
        old_count=len([r for r in tenant_receipts(t["id"]) if not r.get("period_from")])
        unpaid=[x for i,x in enumerate(installments_of(t)) if str(x["from"]) not in paid and i>=old_count]
        nxt=unpaid[0] if unpaid else None
        if nxt:
            st.success(f"القسط التالي: الفترة من {nxt['from']} إلى {nxt['to']} | الاستحقاق {nxt['due']} | المبلغ المسدد {nxt['amount']:,.0f} ﷼")
            with st.form("receipt_form"):
                c1,c2=st.columns(2)
                amount=c1.number_input("المبلغ المسدد (ريال سعودي)", value=float(nxt["amount"]), min_value=0.0)
                method=c2.selectbox("طريقة السداد", ["منصة إيجار","تحويل على الحساب الشخصي","نقدي","تحويل بنكي","شبكة","شيك"])
                rdate=c1.date_input("تاريخ السند", value=date.today())
                invoice_no=c2.text_input("رقم الفاتورة")
                is_invoice=c1.selectbox("فاتورة؟", ["لا","نعم"])
                pay_kind=c2.selectbox("نوع التحصيل", ["كامل الإيجار","دفعة من الإيجار"])
                payer=st.text_input("المسدد", value=t.get("name") or "")
                notes=st.text_input("ملاحظات")
                if st.form_submit_button("💾 حفظ سند القبض مرة واحدة"):
                    payload={"tenant_id":int(t["id"]),"amount":float(amount),"date":str(rdate),"method":method,"notes":notes,
                             "invoice_no":invoice_no,"is_invoice":is_invoice,"pay_kind":pay_kind,"payer":payer,
                             "period_from":str(nxt["from"]),"period_to":str(nxt["to"]),"due_date":str(nxt["due"])}
                    try:
                        supabase.table("receipts").insert(payload).execute()
                    except Exception:
                        # لو أعمدة الفترة مش موجودة في Supabase
                        payload2={k:v for k,v in payload.items() if k not in ("period_from","period_to","due_date")}
                        try: supabase.table("receipts").insert(payload2).execute()
                        except Exception:
                            supabase.table("receipts").insert({"tenant_id":int(t["id"]),"amount":float(amount),"date":str(rdate)}).execute()
                    st.success("✅ تم حفظ السند"); st.rerun()
        st.write("---"); st.subheader("📋 سندات القبض السابقة - مكتملة البيانات")
        for r in sorted(receipts, key=lambda x:x.get("id",0), reverse=True):
            tt=next((x for x in tenants if str(x["id"])==str(r.get("tenant_id"))), {})
            st.markdown(f"<div class='receipt-card'><b>سند #{r.get('id')} - {tt.get('name','')}</b> | العقار: {tt.get('property') or '-'}<br>💰 المبلغ المسدد: <b>{float(r.get('amount') or 0):,.0f} ﷼</b> | الفترة من: {r.get('period_from') or '-'} إلى: {r.get('period_to') or '-'} | الاستحقاق: {r.get('due_date') or '-'}<br>🧾 رقم الفاتورة: {r.get('invoice_no') or '-'} | فاتورة؟: {r.get('is_invoice') or '-'} | تاريخ السند: {r.get('date') or '-'} | طريقة السداد: {r.get('method') or '-'} | نوع التحصيل: {r.get('pay_kind') or '-'} | المسدد: {r.get('payer') or tt.get('name','')} | ملاحظات: {r.get('notes') or '-'}</div>", unsafe_allow_html=True)
            if st.button("🗑️ حذف السند", key=f"del_r_{r.get('id')}", use_container_width=True):
                supabase.table("receipts").delete().eq("id", r["id"]).execute(); st.success("تم حذف السند"); st.rerun()

elif page == "installments":
    st.title("📄 العقود والأقساط")
    rows=[{"المستأجر":x["tenant"].get("name"),"العقار":x["tenant"].get("property") or "-","القسط":x["num"],"الفترة من":str(x["from"]),"الفترة إلى":str(x["to"]),"الاستحقاق":str(x["due"]),"المبلغ شامل الضريبة":x["amount"],"الحالة":"مدفوع" if x["paid"] else "مستحق"} for x in all_inst[:100]]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

elif page == "reports":
    st.title("📊 التقارير")
    st.metric("المحصل", f"{total_paid:,.0f} ﷼")
    st.metric("المستحق", f"{total_due:,.0f} ﷼")
    st.metric("المتأخر", f"{total_late:,.0f} ﷼")

elif page == "settings":
    st.title("⚙️ الإعدادات")
    st.info(f"اسم المؤسسة: {COMPANY}")
    st.write(f"عدد المستأجرين: {len(tenants)}")
    st.write(f"عدد السندات: {len(receipts)}")
    st.caption("لو الفترة من / إلى ما ظهرتش في السند، ضيف في Supabase جدول receipts أعمدة: period_from, period_to, due_date من نوع date")
