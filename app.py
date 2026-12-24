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
def get_supabase(): return create_client(SUPABASE_URL, SUPABASE_KEY)
supabase = get_supabase()

def style(font_size):
    st.markdown(f"""
    <style>
    * {{ font-family:'Sakkal Majalla','Traditional Arabic',Tahoma,Arial,sans-serif !important; font-size:{font_size}px !important; }}
    h1 {{ font-size:{font_size+12}px !important; }} h3 {{ font-size:{font_size+4}px !important; }}
    .stApp {{ background:#F2F2F5; direction:rtl; text-align:right; }}
    section[data-testid="stSidebar"] {{ background:linear-gradient(180deg,#5B2EE5,#4A22C8) !important; direction:rtl; }}
    section[data-testid="stSidebar"] * {{ color:white !important; }}
    section[data-testid="stSidebar"] button {{ background:rgba(255,255,255,.12) !important; border:none !important; border-radius:12px !important; }}
    .tenant-card {{ background:white; border-radius:14px; padding:14px 16px; margin-bottom:8px; box-shadow:0 2px 8px rgba(0,0,0,.06); border-right:5px solid #5B2EE5; line-height:1.9; }}
    .receipt-card {{ background:white; border-radius:14px; padding:14px 16px; margin-bottom:8px; box-shadow:0 2px 8px rgba(0,0,0,.06); border-right:5px solid #0A9D5A; line-height:1.9; }}
    .top-card {{ background:white; border-radius:16px; padding:20px; text-align:center; box-shadow:0 2px 10px rgba(0,0,0,.05); }}
    .top-card h1 {{ color:#5B2EE5; }}
    .table-title {{ background:#5B2EE5; color:white; padding:12px 16px; border-radius:12px 12px 0 0; font-weight:800; margin-top:20px; }}
    .table-title-2 {{ background:#E11D48; color:white; padding:12px 16px; border-radius:12px 12px 0 0; font-weight:800; margin-top:20px; }}
    .table-title-3 {{ background:#0A7A3A; color:white; padding:12px 16px; border-radius:12px 12px 0 0; font-weight:800; margin-top:20px; }}
    </style>""", unsafe_allow_html=True)

USERS = {"admin":"1234", "safar":"2026"}
if "logged_in" not in st.session_state: st.session_state.logged_in=False
if "page" not in st.session_state: st.session_state.page="home"
style(20 if st.session_state.page=="home" else 18)

if not st.session_state.logged_in:
    st.markdown(f"<h1 style='text-align:center'>🏠 {COMPANY}</h1><h3 style='text-align:center'>تسجيل الدخول</h3>", unsafe_allow_html=True)
    c1,c2,c3=st.columns([1,2,1])
    with c2:
        u=st.text_input("👤 اسم المستخدم"); p=st.text_input("🔒 كلمة السر", type="password")
        if st.button("دخول", use_container_width=True):
            if USERS.get(u)==p: st.session_state.logged_in=True; st.session_state.username=u; st.rerun()
            else: st.error("اسم المستخدم أو كلمة السر غلط")
    st.stop()

def load(table):
    try: return supabase.table(table).select("*").order("id").execute().data or []
    except Exception as e: st.error(f"خطأ تحميل {table}: {e}"); return []

tenants=load("tenants"); receipts=load("receipts")

def parse_date(v, default=None):
    try: return pd.to_datetime(v).date()
    except: return default

def months_of(t):
    s=str(t.get("type") or "")
    if "ربع" in s or "3" in s: return 3
    if "نصف" in s or "6" in s: return 6
    if "شهري" in s: return 1
    return 12

def contract_end(t):
    start=parse_date(t.get("start_date"), date(2026,10,1))
    end=parse_date(t.get("end_date"))
    if end: return end
    return start+relativedelta(months=int(t.get("duration") or 12))-pd.Timedelta(days=1)

def installments_of(t):
    start=parse_date(t.get("start_date"), date(2026,10,1)); end=contract_end(t); m=months_of(t)
    total=float(t.get("total") or 0) or float(t.get("rent") or 0)+float(t.get("tax") or 0)
    rows=[]; cur=start; i=1
    while cur<=end:
        rows.append({"num":i,"from":cur,"to":min(cur+relativedelta(months=m)-pd.Timedelta(days=1),end),"due":cur,"amount":total})
        cur+=relativedelta(months=m); i+=1
    return rows

def tenant_receipts(tid): return [r for r in receipts if str(r.get("tenant_id"))==str(tid)]

all_inst=[]
for t in tenants:
    paid={str(r.get("period_from")) for r in tenant_receipts(t["id"]) if r.get("period_from")}
    old=len([r for r in tenant_receipts(t["id"]) if not r.get("period_from")])
    for idx,ins in enumerate(installments_of(t)):
        is_paid=str(ins["from"]) in paid or idx<old
        all_inst.append({**ins,"tenant":t,"paid":is_paid,"remaining":0 if is_paid else ins["amount"]})

today=date.today()
total_paid=sum(float(r.get("amount") or 0) for r in receipts)
due_list=[x for x in all_inst if not x["paid"] and x["due"]>=today]
late_list=[x for x in all_inst if not x["paid"] and x["due"]<today]
total_due=sum(x["remaining"] for x in due_list); total_late=sum(x["remaining"] for x in late_list)

with st.sidebar:
    st.markdown(f"### 🏠 {COMPANY}"); st.markdown(f"أهلا بيك: **{st.session_state.get('username','')}**")
    if st.button("🚪 تسجيل خروج", use_container_width=True): st.session_state.logged_in=False; st.rerun()
    st.markdown("---")
    for label,key in [("🏠  لوحة التحكم","home"),("👥  المستأجرين","tenants"),("🧾  سند قبض","receipt"),("📄  العقود والأقساط","installments"),("📊  التقارير","reports"),("⚙️  الإعدادات","settings")]:
        if st.button(label, use_container_width=True): st.session_state.page=key; st.rerun()

page=st.session_state.page

def action_buttons(prefix, item_id):
    b1,b2,b3,b4=st.columns(4)
    return (b1.button("💾 حفظ",key=f"{prefix}_save_{item_id}",use_container_width=True),
            b2.button("✏️ تعديل",key=f"{prefix}_edit_{item_id}",use_container_width=True),
            b3.button("🖨️ طباعة",key=f"{prefix}_print_{item_id}",use_container_width=True),
            b4.button("🗑️ حذف",key=f"{prefix}_del_{item_id}",use_container_width=True))

if page=="home":
    st.markdown(f"### لوحة التحكم &nbsp; <span style='color:#888'>آخر تحديث {datetime.now().strftime('%d/%m/%Y')}</span>", unsafe_allow_html=True)
    c1,c2,c3=st.columns(3)
    c1.markdown(f"<div class='top-card'><h3>إجمالي المستحق حتى نهاية العقود</h3><h1>{total_due:,.0f} ﷼</h1></div>", unsafe_allow_html=True)
    c2.markdown(f"<div class='top-card'><h3>المحصل</h3><h1>{total_paid:,.0f} ﷼</h1></div>", unsafe_allow_html=True)
    c3.markdown(f"<div class='top-card'><h3>المتأخر</h3><h1>{total_late:,.0f} ﷼</h1></div>", unsafe_allow_html=True)

    st.markdown("<div class='table-title'>📅 جدول 1: الإيجارات المستحقة السداد</div>", unsafe_allow_html=True)
    rows=[{"اسم المستأجر":x["tenant"].get("name"),"العقار":x["tenant"].get("property") or "-","قيمة الإيجار المستحق":x["amount"],"تاريخ الاستحقاق":str(x["due"]),"الفترة من":str(x["from"]),"الفترة إلى":str(x["to"]),"عدد الأيام المتبقية على السداد":(x["due"]-today).days} for x in sorted(due_list,key=lambda z:z["due"])]
    if rows: st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)
    else: st.info("لا توجد إيجارات مستحقة قادمة")

    st.markdown("<div class='table-title-2'>⚠️ جدول 2: المستأجرين المتأخرين</div>", unsafe_allow_html=True)
    rows=[{"اسم المستأجر":x["tenant"].get("name"),"العقار":x["tenant"].get("property") or "-","قيمة الإيجار المتأخر":x["amount"],"تاريخ الاستحقاق":str(x["due"]),"الفترة من":str(x["from"]),"الفترة إلى":str(x["to"]),"عدد أيام التأخير":(today-x["due"]).days} for x in sorted(late_list,key=lambda z:z["due"])]
    if rows: st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)
    else: st.info("لا توجد إيجارات متأخرة")

    st.markdown("<div class='table-title-3'>📄 جدول 3: تواريخ انتهاء العقود</div>", unsafe_allow_html=True)
    rows=[{"اسم المستأجر":t.get("name"),"العقار":t.get("property") or "-","قيمة الإيجار شامل الضريبة":t.get("total") or 0,"بداية العقد":str(parse_date(t.get("start_date"),date(2026,10,1))),"نهاية العقد":str(contract_end(t)),"المتبقي بالأيام":(contract_end(t)-today).days} for t in tenants]
    if rows: st.dataframe(pd.DataFrame(sorted(rows,key=lambda z:z["نهاية العقد"])),use_container_width=True,hide_index=True)
    else: st.info("لا توجد عقود")

elif page=="tenants":
    st.title("👥 كارت المستأجر")
    with st.form("add_tenant"):
        c1,c2=st.columns(2)
        name=c1.text_input("الاسم التجاري *"); agent=c2.text_input("المفوض"); id_number=c1.text_input("الهوية"); phone=c2.text_input("الجوال")
        prop=c1.text_input("العقار / المحل"); rent=c2.number_input("الإيجار",min_value=0.0,step=100.0); tax=c1.number_input("الضريبة",min_value=0.0,step=100.0)
        typ=c2.selectbox("نوع السداد",["شهري","ربع سنوي","نصف سنوي","سنوي"]); start=c1.date_input("بداية العقد",value=date(2026,10,1))
        if st.form_submit_button("💾 حفظ المستأجر"):
            data={"name":name,"agent":agent,"id_number":id_number,"phone":phone,"property":prop,"rent":rent,"tax":tax,"total":rent+tax,"type":typ,"start_date":str(start)}
            try: supabase.table("tenants").insert(data).execute(); st.success("✅ تم الحفظ"); st.rerun()
            except Exception as e: st.error(f"خطأ: {e}")
    st.write("---")
    for t in tenants:
        end=contract_end(t)
        st.markdown(f"<div class='tenant-card'><b>{t.get('name')}</b> #{t.get('id')} - {t.get('property') or ''}<br>👤 المفوض: {t.get('agent') or '-'} | 🪪 الهوية: {t.get('id_number') or '-'} | 📞 {t.get('phone') or '-'}<br>💰 الإيجار: {float(t.get('rent') or 0):,.0f} | الضريبة: {float(t.get('tax') or 0):,.0f} | الإجمالي: {float(t.get('total') or 0):,.0f} ﷼ | النوع: {t.get('type') or '-'}<br>📅 بداية العقد: {t.get('start_date')} | نهاية العقد: {end}</div>",unsafe_allow_html=True)
        save,edit,pr,delete=action_buttons("tenant",t["id"])
        if save: st.success("💾 البيانات محفوظة")
        if edit: st.session_state[f"edit_t_{t['id']}"]=True
        if st.session_state.get(f"edit_t_{t['id']}"):
            nn=st.text_input("الاسم التجاري",value=t.get("name") or "",key=f"en_{t['id']}")
            np=st.text_input("الجوال",value=t.get("phone") or "",key=f"ep_{t['id']}")
            nprop=st.text_input("العقار",value=t.get("property") or "",key=f"epr_{t['id']}")
            if st.button("💾 حفظ التعديل",key=f"esave_{t['id']}"):
                supabase.table("tenants").update({"name":nn,"phone":np,"property":nprop}).eq("id",t["id"]).execute()
                st.session_state[f"edit_t_{t['id']}"]=False; st.rerun()
        if pr:
            txt=f"{COMPANY}\nكارت مستأجر\nالاسم: {t.get('name')}\nالمفوض: {t.get('agent')}\nالهوية: {t.get('id_number')}\nالجوال: {t.get('phone')}\nالعقار: {t.get('property')}\nالإجمالي: {t.get('total')} ريال\nبداية العقد: {t.get('start_date')}\nنهاية العقد: {end}"
            st.code(txt); st.download_button("🖨️ تحميل للطباعة",txt.encode("utf-8"),f"tenant_{t['id']}.txt",key=f"dl_t_{t['id']}")
        if delete: supabase.table("tenants").delete().eq("id",t["id"]).execute(); st.rerun()
        st.write("---")

elif page=="receipt":
    st.title("🧾 سند قبض")
    if tenants:
        names=[t["name"] for t in tenants]; sel=st.selectbox("اختر المستأجر",names); t=tenants[names.index(sel)]
        paid={str(r.get("period_from")) for r in tenant_receipts(t["id"]) if r.get("period_from")}
        old=len([r for r in tenant_receipts(t["id"]) if not r.get("period_from")])
        unpaid=[x for i,x in enumerate(installments_of(t)) if str(x["from"]) not in paid and i>=old]
        if unpaid:
            nxt=unpaid[0]
            st.success(f"القسط التالي: الفترة من {nxt['from']} إلى {nxt['to']} | الاستحقاق {nxt['due']} | المبلغ {nxt['amount']:,.0f} ﷼")
            with st.form("receipt_form"):
                c1,c2=st.columns(2)
                amount=c1.number_input("المبلغ المسدد",value=float(nxt["amount"]),min_value=0.0)
                method=c2.selectbox("طريقة السداد",["منصة إيجار","تحويل على الحساب الشخصي","نقدي","تحويل بنكي","شبكة","شيك"])
                rdate=c1.date_input("تاريخ السند",value=date.today()); invoice_no=c2.text_input("رقم الفاتورة")
                is_invoice=c1.selectbox("فاتورة؟",["لا","نعم"]); pay_kind=c2.selectbox("نوع التحصيل",["كامل الإيجار","دفعة من الإيجار"])
                payer=st.text_input("المسدد",value=t.get("name") or ""); notes=st.text_input("ملاحظات")
                if st.form_submit_button("💾 حفظ سند القبض"):
                    payload={"tenant_id":int(t["id"]),"amount":float(amount),"date":str(rdate),"method":method,"notes":notes,"invoice_no":invoice_no,"is_invoice":is_invoice,"pay_kind":pay_kind,"payer":payer,"period_from":str(nxt["from"]),"period_to":str(nxt["to"]),"due_date":str(nxt["due"])}
                    try: supabase.table("receipts").insert(payload).execute()
                    except Exception:
                        payload2={k:v for k,v in payload.items() if k not in ("period_from","period_to","due_date")}
                        try: supabase.table("receipts").insert(payload2).execute()
                        except Exception: supabase.table("receipts").insert({"tenant_id":int(t["id"]),"amount":float(amount),"date":str(rdate)}).execute()
                    st.success("✅ تم حفظ السند"); st.rerun()
        else: st.success("كل أقساط العقد حتى نهايته مدفوعة ✅")
    st.write("---"); st.subheader("📋 سندات القبض السابقة")
    for r in sorted(receipts,key=lambda x:x.get("id",0),reverse=True):
        tt=next((x for x in tenants if str(x["id"])==str(r.get("tenant_id"))),{})
        st.markdown(f"<div class='receipt-card'><b>سند #{r.get('id')} - {tt.get('name','')}</b> | العقار: {tt.get('property') or '-'}<br>💰 المبلغ المسدد: {float(r.get('amount') or 0):,.0f} ﷼ | الفترة من: {r.get('period_from') or '-'} إلى: {r.get('period_to') or '-'} | الاستحقاق: {r.get('due_date') or '-'}<br>🧾 رقم الفاتورة: {r.get('invoice_no') or '-'} | تاريخ السند: {r.get('date') or '-'} | طريقة السداد: {r.get('method') or '-'} | نوع التحصيل: {r.get('pay_kind') or '-'} | المسدد: {r.get('payer') or tt.get('name','')}</div>",unsafe_allow_html=True)
        save,edit,pr,delete=action_buttons("receipt",r["id"])
        if save: st.success("💾 السند محفوظ")
        if edit: st.session_state[f"edit_r_{r['id']}"]=True
        if st.session_state.get(f"edit_r_{r['id']}"):
            na=st.number_input("المبلغ الجديد",value=float(r.get("amount") or 0),key=f"era_{r['id']}")
            if st.button("💾 حفظ التعديل",key=f"ersave_{r['id']}"):
                supabase.table("receipts").update({"amount":na}).eq("id",r["id"]).execute(); st.session_state[f"edit_r_{r['id']}"]=False; st.rerun()
        if pr:
            txt=f"{COMPANY}\nسند قبض #{r.get('id')}\nالمستأجر: {tt.get('name')}\nالمبلغ المسدد: {r.get('amount')} ريال\nالفترة من: {r.get('period_from')} إلى: {r.get('period_to')}\nالاستحقاق: {r.get('due_date')}\nتاريخ السند: {r.get('date')}\nطريقة السداد: {r.get('method')}"
            st.code(txt); st.download_button("🖨️ تحميل للطباعة",txt.encode("utf-8"),f"receipt_{r['id']}.txt",key=f"dl_r_{r['id']}")
        if delete: supabase.table("receipts").delete().eq("id",r["id"]).execute(); st.rerun()
        st.write("---")

elif page=="installments":
    st.title("📄 العقود والأقساط حتى نهاية العقد")
    rows=[{"اسم المستأجر":x["tenant"].get("name"),"العقار":x["tenant"].get("property") or "-","القسط":x["num"],"الفترة من":str(x["from"]),"الفترة إلى":str(x["to"]),"تاريخ الاستحقاق":str(x["due"]),"قيمة الإيجار":x["amount"],"الحالة":"مسدد" if x["paid"] else "مستحق","عدد الأيام المتبقية / التأخير":(x["due"]-today).days} for x in all_inst]
    if rows: st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True)

elif page=="reports":
    st.title("📊 التقارير الشاملة")
    c1,c2,c3=st.columns(3)
    c1.metric("✅ إجمالي المسدد",f"{total_paid:,.0f} ﷼")
    c2.metric("⏳ إجمالي المستحق",f"{total_due:,.0f} ﷼")
    c3.metric("⚠️ إجمالي المتأخر",f"{total_late:,.0f} ﷼")

    st.markdown("<div class='table-title-3'>✅ تقرير المسدد</div>",unsafe_allow_html=True)
    rows=[]
    for r in sorted(receipts,key=lambda x:str(x.get("date") or ""),reverse=True):
        tt=next((x for x in tenants if str(x["id"])==str(r.get("tenant_id"))),{})
        rows.append({"اسم المستأجر":tt.get("name"),"العقار":tt.get("property") or "-","قيمة الإيجار المسدد":float(r.get("amount") or 0),"تاريخ السداد":r.get("date") or "-","الفترة من":r.get("period_from") or "-","الفترة إلى":r.get("period_to") or "-","طريقة السداد":r.get("method") or "-","رقم الفاتورة":r.get("invoice_no") or "-"})
    if rows:
        df=pd.DataFrame(rows); st.dataframe(df,use_container_width=True,hide_index=True)
        st.caption(f"إجمالي المسدد: {df['قيمة الإيجار المسدد'].sum():,.0f} ﷼ - عدد السندات: {len(df)}")
        st.download_button("📥 تصدير تقرير المسدد",df.to_csv(index=False).encode("utf-8-sig"),"paid.csv",use_container_width=True)
    else: st.info("لا يوجد مسدد")

    st.markdown("<div class='table-title'>⏳ تقرير المستحق - حتى نهاية العقد</div>",unsafe_allow_html=True)
    rows=[{"اسم المستأجر":x["tenant"].get("name"),"العقار":x["tenant"].get("property") or "-","قيمة الإيجار المستحق":x["amount"],"تاريخ الاستحقاق":str(x["due"]),"الفترة من":str(x["from"]),"الفترة إلى":str(x["to"]),"عدد الأيام المتبقية على السداد":(x["due"]-today).days} for x in sorted(due_list,key=lambda z:z["due"])]
    if rows:
        df=pd.DataFrame(rows); st.dataframe(df,use_container_width=True,hide_index=True)
        st.caption(f"إجمالي المستحق: {df['قيمة الإيجار المستحق'].sum():,.0f} ﷼ - عدد الأقساط: {len(df)}")
        st.download_button("📥 تصدير تقرير المستحق",df.to_csv(index=False).encode("utf-8-sig"),"due.csv",use_container_width=True)
    else: st.info("لا يوجد مستحق قادم حتى نهاية العقود")

    st.markdown("<div class='table-title-2'>⚠️ تقرير المتأخر</div>",unsafe_allow_html=True)
    rows=[{"اسم المستأجر":x["tenant"].get("name"),"العقار":x["tenant"].get("property") or "-","قيمة الإيجار المتأخر":x["amount"],"تاريخ الاستحقاق":str(x["due"]),"الفترة من":str(x["from"]),"الفترة إلى":str(x["to"]),"عدد أيام التأخير":(today-x["due"]).days} for x in sorted(late_list,key=lambda z:z["due"])]
    if rows:
        df=pd.DataFrame(rows); st.dataframe(df,use_container_width=True,hide_index=True)
        st.caption(f"إجمالي المتأخر: {df['قيمة الإيجار المتأخر'].sum():,.0f} ﷼ - عدد الأقساط: {len(df)}")
        st.download_button("📥 تصدير تقرير المتأخر",df.to_csv(index=False).encode("utf-8-sig"),"late.csv",use_container_width=True)
    else: st.info("لا يوجد متأخر")

elif page=="settings":
    st.title("⚙️ الإعدادات"); st.info(COMPANY); st.write(f"عدد المستأجرين: {len(tenants)}"); st.write(f"عدد السندات: {len(receipts)}")
