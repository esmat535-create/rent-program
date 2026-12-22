import streamlit as st
import sqlite3
import pandas as pd
from datetime import date, datetime
from dateutil.relativedelta import relativedelta

COMPANY = "مؤسسة سفر مشيلح الشهراني"
DB = "rents.db"
st.set_page_config(page_title=COMPANY, layout="wide", initial_sidebar_state="expanded")

# ===== شاشة الدخول =====
USERS = {
    "admin": "1234",
    "safar": "2026",
}

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if not st.session_state.logged_in:
    st.markdown("<h1 style='text-align:center'>🏠 مؤسسة سفر مشيلح الشهراني</h1>", unsafe_allow_html=True)
    st.markdown("<h3 style='text-align:center'>تسجيل الدخول</h3>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns([1,2,1])
    with c2:
        username = st.text_input("👤 اسم المستخدم")
        password = st.text_input("🔒 كلمة السر", type="password")
        if st.button("دخول", use_container_width=True):
            if username in USERS and USERS[username] == password:
                st.session_state.logged_in = True
                st.session_state.username = username
                st.success("أهلا بيك، تم الدخول")
                st.rerun()
            else:
                st.error("اسم المستخدم أو كلمة السر غلط")
    st.stop()
# ===== نهاية شاشة الدخول =====

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;700;900&display=swap');
* { font-family: 'Cairo', sans-serif !important; }
.stApp { background: #F2F2F5; direction: rtl; text-align: right; }
section[data-testid="stSidebar"] { background: linear-gradient(180deg,#5B2EE5,#4A22C8) !important; direction: rtl; }
section[data-testid="stSidebar"] * { color: white !important; }
section[data-testid="stSidebar"] button { background: rgba(255,255,255,0.12) !important; border: none !important; border-radius: 12px !important; text-align: right !important; }
.tenant-card { background: white; border-radius: 14px; padding: 14px 16px; margin-bottom: 10px; box-shadow: 0 2px 8px rgba(0,0,0,0.06); border-right: 5px solid #5B2EE5; }
.receipt-card { background: white; border-radius: 14px; padding: 14px 16px; margin-bottom: 10px; box-shadow: 0 2px 8px rgba(0,0,0,0.06); border-right: 5px solid #0A9D5A; }
.top-card { background: white; border-radius: 16px; padding: 20px; box-shadow: 0 2px 10px rgba(0,0,0,0.05); text-align: center; }
.top-card h3 { color: #666; font-size: 16px; margin: 0; }
.top-card h1 { color: #5B2EE5; font-size: 26px; margin: 5px 0; }
.list-box { background: white; border-radius: 16px; padding: 18px; box-shadow: 0 2px 10px rgba(0,0,0,0.05); }
.badge-live { background: #D6F5E3; color: #0A7A3A; padding: 3px 12px; border-radius: 20px; font-size: 12px; font-weight: 700; }
.table-title { background: #5B2EE5; color: white; padding: 12px 16px; border-radius: 12px 12px 0 0; font-size: 18px; font-weight: 800; margin-top: 20px; }
.table-title-2 { background: #E11D48; color: white; padding: 12px 16px; border-radius: 12px 12px 0 0; font-size: 18px; font-weight: 800; margin-top: 20px; }
.table-title-3 { background: #0A7A3A; color: white; padding: 12px 16px; border-radius: 12px 12px 0 0; font-size: 18px; font-weight: 800; margin-top: 20px; }
</style>
""", unsafe_allow_html=True)

def conn():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row; return c

def init():
    c = conn()
    c.execute("CREATE TABLE IF NOT EXISTS tenants (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, agent TEXT, id_number TEXT, phone TEXT, property TEXT, rent REAL, tax REAL, total REAL, type TEXT, start_date TEXT, end_date TEXT, meter TEXT, services TEXT, duration INTEGER)")
    c.execute("CREATE TABLE IF NOT EXISTS installments (id INTEGER PRIMARY KEY AUTOINCREMENT, tenant_id INTEGER, due_date TEXT, amount REAL, paid_amount REAL DEFAULT 0, status TEXT DEFAULT 'مستحق')")
    c.execute("CREATE TABLE IF NOT EXISTS receipts (id INTEGER PRIMARY KEY AUTOINCREMENT, tenant_id INTEGER, amount REAL, date TEXT, method TEXT, notes TEXT, invoice_no TEXT, is_invoice TEXT, pay_kind TEXT, payer TEXT)")
    try:
        cols = [r[1] for r in c.execute("PRAGMA table_info(tenants)").fetchall()]
        for col, typ in [("agent","TEXT"),("id_number","TEXT"),("tax","REAL"),("total","REAL"),("end_date","TEXT"),("meter","TEXT"),("services","TEXT")]:
            if col not in cols: c.execute(f"ALTER TABLE tenants ADD COLUMN {col} {typ}")
        colsR = [r[1] for r in c.execute("PRAGMA table_info(receipts)").fetchall()]
        for col, typ in [("invoice_no","TEXT"),("is_invoice","TEXT"),("pay_kind","TEXT"),("payer","TEXT")]:
            if col not in colsR: c.execute(f"ALTER TABLE receipts ADD COLUMN {col} {typ}")
        cols2 = [r[1] for r in c.execute("PRAGMA table_info(installments)").fetchall()]
        if "paid_amount" not in cols2: c.execute("ALTER TABLE installments ADD COLUMN paid_amount REAL DEFAULT 0")
    except: pass
    # تم حذف اوامر DELETE اللي كانت بتمسح البيانات تلقائيا - مهم جدا
    c.commit(); c.close()
init()

def get_tenants():
    c = conn(); r = c.execute("SELECT * FROM tenants ORDER BY id DESC").fetchall(); c.close(); return r
def get_installments():
    c = conn(); r = c.execute("SELECT i.*, t.name, t.property, t.type as ttype, (i.amount - IFNULL(i.paid_amount,0)) as remaining FROM installments i JOIN tenants t ON t.id=i.tenant_id ORDER BY i.due_date DESC").fetchall(); c.close(); return r
def get_receipts():
    c = conn(); r = c.execute("SELECT r.*, t.name, t.property FROM receipts r JOIN tenants t ON t.id=r.tenant_id ORDER BY r.id DESC").fetchall(); c.close(); return r

with st.sidebar:
    st.markdown(f"### 🏠 {COMPANY}")
    st.markdown(f"أهلا بيك: **{st.session_state.get('username','')}**")
    if st.button("🚪 تسجيل خروج", use_container_width=True):
        st.session_state.logged_in = False
        st.rerun()
    st.markdown("---")
    if st.button("🏠  لوحة التحكم", use_container_width=True): st.session_state.page="home"
    if st.button("👥  المستأجرين", use_container_width=True): st.session_state.page="tenants"
    if st.button("🧾  سند قبض", use_container_width=True): st.session_state.page="receipt"
    if st.button("📄  العقود والأقساط", use_container_width=True): st.session_state.page="installments"
    if st.button("📊  التقارير", use_container_width=True): st.session_state.page="reports"
    if st.button("⚙️  الإعدادات", use_container_width=True): st.session_state.page="settings"
    st.markdown("---"); st.caption("نسخة 2026 - 3 جداول في لوحة التحكم")

if "page" not in st.session_state: st.session_state.page="home"
if "edit_tenant_id" not in st.session_state: st.session_state.edit_tenant_id=None
if "edit_receipt_id" not in st.session_state: st.session_state.edit_receipt_id=None
if "filter_tenant" not in st.session_state: st.session_state.filter_tenant=None

page = st.session_state.page
tenants = get_tenants(); installments = get_installments(); receipts = get_receipts()
total_due = sum([x["remaining"] for x in installments if x["status"] in ("مستحق","مسدد جزئي")])
total_paid = sum([x["amount"] for x in receipts])
total_late = sum([x["remaining"] for x in installments if x["status"] in ("مستحق","مسدد جزئي") and x["due_date"] < str(date.today())])

def tenant_card(t):
    c = conn(); rows = c.execute("SELECT amount, paid_amount, status, due_date FROM installments WHERE tenant_id=?", (t["id"],)).fetchall(); c.close()
    rem = sum([(r["amount"]-(r["paid_amount"] or 0)) for r in rows if r["status"] in ("مستحق","مسدد جزئي")])
    paid_sum = sum([(r["paid_amount"] or 0) for r in rows])
    late_count = len([r for r in rows if r["status"] in ("مستحق","مسدد جزئي") and r["due_date"] < str(date.today())])
    st.markdown(f"<div class='tenant-card'><b style='font-size:18px'>{t['name']}</b> &nbsp; <span style='color:#888'>#{t['id']} - {t['property'] or ''}</span><br><span>👤 المفوض: {t['agent'] or '-'} | 🪪 الهوية: {t['id_number'] or '-'} | 📞 {t['phone'] or '-'}</span><br><span>💰 الإيجار: {t['rent'] or 0:,.0f} | 🧾 الضريبة: {t['tax'] or 0:,.0f} | الإجمالي: {t['total'] or 0:,.0f} ﷼ | 📅 {t['type']} | بداية: {t['start_date']} | نهاية: {t['end_date'] or ''}</span><br><span>🔌 عداد: {t['meter'] or '-'} | 🛎️ خدمات: {t['services'] or 'لا يوجد خدمات'} | ✅ مدفوع: {paid_sum:,.0f} | ⏳ باقي: <b style='color:#E11D48'>{rem:,.0f}</b> | ⚠️ متأخر: {late_count}</span></div>", unsafe_allow_html=True)
    b1,b2,b3,b4 = st.columns(4)
    if b1.button("✏️ تعديل", key=f"edit_t_{t['id']}", use_container_width=True):
        st.session_state.edit_tenant_id = t["id"]; st.rerun()
    if b2.button("🗑️ حذف", key=f"del_t_{t['id']}", use_container_width=True):
        cc = conn(); cc.execute("DELETE FROM tenants WHERE id=?", (t["id"],)); cc.execute("DELETE FROM installments WHERE tenant_id=?", (t["id"],)); cc.execute("DELETE FROM receipts WHERE tenant_id=?", (t["id"],)); cc.commit(); cc.close(); st.success(f"تم حذف {t['name']}"); st.rerun()
    if b3.button("🔒 قفل", key=f"lock_t_{t['id']}", use_container_width=True):
        cc = conn(); cc.execute("UPDATE installments SET status='ملغي' WHERE tenant_id=? AND status IN ('مستحق','مسدد جزئي')", (t["id"],)); cc.commit(); cc.close(); st.success("تم قفل المستأجر"); st.rerun()
    if b4.button("👁️ أقساط", key=f"show_t_{t['id']}", use_container_width=True):
        st.session_state.page="installments"; st.session_state.filter_tenant=t["id"]; st.rerun()
    if st.session_state.edit_tenant_id == t["id"]:
        st.markdown("---"); st.subheader(f"✏️ تعديل: {t['name']}")
        e1,e2 = st.columns(2)
        nn = e1.text_input("الاسم التجاري", value=t["name"] or "", key=f"en_{t['id']}")
        na = e2.text_input("المفوض", value=t["agent"] or "", key=f"ea_{t['id']}")
        nid = e1.text_input("الهوية", value=t["id_number"] or "", key=f"eid_{t['id']}")
        np = e2.text_input("الجوال", value=t["phone"] or "", key=f"ep_{t['id']}")
        nprop = e1.text_input("العقار", value=t["property"] or "", key=f"epr_{t['id']}")
        nrent = e2.number_input("الإيجار", value=float(t["rent"] or 0), key=f"er_{t['id']}")
        ntax = e1.number_input("الضريبة", value=float(t["tax"] or 0), key=f"etax_{t['id']}")
        nmeter = e2.text_input("عداد الكهرباء", value=t["meter"] or "", key=f"emet_{t['id']}")
        nserv = st.text_input("الخدمات", value=t["services"] or "", key=f"eserv_{t['id']}")
        b1x,b2x = st.columns(2)
        if b1x.button("💾 حفظ التعديل", key=f"save_t_{t['id']}", use_container_width=True):
            ntotal = nrent + ntax
            cc = conn(); cc.execute("UPDATE tenants SET name=?, agent=?, id_number=?, phone=?, property=?, rent=?, tax=?, total=?, meter=?, services=? WHERE id=?", (nn,na,nid,np,nprop,nrent,ntax,ntotal,nmeter,nserv,t["id"])); cc.commit(); cc.close(); st.session_state.edit_tenant_id=None; st.success("تم التعديل"); st.rerun()
        if b2x.button("❌ إلغاء", key=f"cancel_t_{t['id']}", use_container_width=True): st.session_state.edit_tenant_id=None; st.rerun()

def receipt_card(r):
    st.markdown(f"<div class='receipt-card'><b>سند #{r['id']} - {r['name']}</b> &nbsp; {r['property'] or ''}<br><span>🧾 رقم الفاتورة: {r['invoice_no'] or '-'} | فاتورة؟: {r['is_invoice'] or '-'} | 💰 المبلغ: <b style='color:green'>{r['amount']:,.0f} ﷼</b> | 📅 {r['date']} | 💳 {r['method']} | 📦 {r['pay_kind'] or ''} | 👤 المسدد: {r['payer'] or r['name']} | 📝 {r['notes'] or ''}</span></div>", unsafe_allow_html=True)
    rb1,rb2 = st.columns(2)
    if rb1.button("✏️ تعديل السند", key=f"edit_r_{r['id']}", use_container_width=True):
        st.session_state.edit_receipt_id = r["id"]; st.rerun()
    if rb2.button("🗑️ حذف السند", key=f"del_r_{r['id']}", use_container_width=True):
        cc = conn(); cc.execute("DELETE FROM receipts WHERE id=?", (r["id"],)); cc.commit(); cc.close(); st.success("تم حذف السند"); st.rerun()
    if st.session_state.edit_receipt_id == r["id"]:
        st.markdown("---"); st.subheader(f"✏️ تعديل سند #{r['id']}")
        x1,x2 = st.columns(2)
        na = x1.number_input("المبلغ الجديد", value=float(r["amount"] or 0), key=f"era_{r['id']}")
        methods = ["منصة إيجار","تحويل على الحساب الشخصي","نقدي","تحويل بنكي","شبكة","شيك"]
        nm = x2.selectbox("طريقة السند", methods, index=methods.index(r["method"]) if r["method"] in methods else 0, key=f"erm_{r['id']}")
        ninv = x1.text_input("رقم الفاتورة", value=r["invoice_no"] or "", key=f"erinv_{r['id']}")
        nis = x2.selectbox("فاتورة؟", ["لا","نعم"], index=1 if r["is_invoice"]=="نعم" else 0, key=f"eris_{r['id']}")
        nkind = x1.selectbox("كامل / دفعة", ["كامل الإيجار","دفعة من الإيجار"], index=1 if r["pay_kind"]=="دفعة من الإيجار" else 0, key=f"erkind_{r['id']}")
        npayer = x2.text_input("المسدد", value=r["payer"] or r["name"], key=f"erpayer_{r['id']}")
        nn = st.text_input("ملاحظات", value=r["notes"] or "", key=f"ern_{r['id']}")
        y1,y2 = st.columns(2)
        if y1.button("💾 حفظ", key=f"save_r_{r['id']}", use_container_width=True):
            cc = conn(); cc.execute("UPDATE receipts SET amount=?, method=?, notes=?, invoice_no=?, is_invoice=?, pay_kind=?, payer=? WHERE id=?", (na,nm,nn,ninv,nis,nkind,npayer,r["id"])); cc.commit(); cc.close(); st.session_state.edit_receipt_id=None; st.success("تم التعديل"); st.rerun()
        if y2.button("❌ إلغاء", key=f"cancel_r_{r['id']}", use_container_width=True): st.session_state.edit_receipt_id=None; st.rerun()

def days_between(d1_str, d2):
    try:
        d1 = datetime.strptime(d1_str, "%Y-%m-%d").date()
        return (d1 - d2).days
    except:
        return 0

if page=="home":
    st.markdown(f"### لوحة التحكم &nbsp; <span style='font-size:14px;color:#888'>آخر تحديث {datetime.now().strftime('%d %B %Y في %I:%M %p')}</span>", unsafe_allow_html=True)
    c1,c2,c3 = st.columns(3)
    with c1: st.markdown(f"<div class='top-card'><h3>إجمالي المستحق (الباقي)</h3><h1>{total_due:,.0f} ﷼</h1></div>", unsafe_allow_html=True)
    with c2: st.markdown(f"<div class='top-card'><h3>المحصل</h3><h1>{total_paid:,.0f} ﷼</h1></div>", unsafe_allow_html=True)
    with c3: st.markdown(f"<div class='top-card'><h3>المتأخر (الباقي فقط)</h3><h1>{total_late:,.0f} ﷼</h1></div>", unsafe_allow_html=True)
    today = date.today()
    due_list = []
    late_list = []
    for ins in installments:
        if ins["status"] not in ("مستحق","مسدد جزئي"): continue
        amount_show = ins["remaining"]
        d = days_between(ins["due_date"], today)
        if d >= 0:
            due_list.append({"اسم المستأجر التجاري": ins["name"], "قيمة الإيجار شامل ضريبة القيمة المضافة": amount_show, "تاريخ الاستحقاق": ins["due_date"], "المدة المتبقية على الإيجار بالايام": d, "_sort": ins["due_date"]})
        else:
            late_list.append({"اسم المستأجر التجاري": ins["name"], "قيمة الإيجار شامل ضريبة القيمة المضافة": amount_show, "تاريخ الاستحقاق": ins["due_date"], "المدة المتأخرة عن السداد بالايام": abs(d), "_sort": ins["due_date"]})
    due_list = sorted(due_list, key=lambda x: x["_sort"])
    late_list = sorted(late_list, key=lambda x: x["_sort"])
    contract_list = []
    for t in tenants:
        if not t["end_date"]: continue
        d = days_between(t["end_date"], today)
        contract_list.append({"اسم المستأجر التجاري": t["name"], "قيمة الإيجار شامل ضريبة القيمة المضافة": t["total"] or 0, "تاريخ نهاية العقد": t["end_date"], "المدة المتبقية على نهاية العقد بالايام": d, "_sort": t["end_date"]})
    contract_list = sorted(contract_list, key=lambda x: x["_sort"])
    st.markdown("<div class='table-title'>📅 جدول رقم 1: الإيجارات المستحقة - مرتبة حسب تاريخ الاستحقاق الأقرب</div>", unsafe_allow_html=True)
    if due_list:
        df1 = pd.DataFrame([{k:v for k,v in x.items() if k != "_sort"} for x in due_list])
        st.dataframe(df1, use_container_width=True, hide_index=True, height=min(400, 60 + len(df1)*35))
        st.caption(f"إجمالي المستحق: {sum([x['قيمة الإيجار شامل ضريبة القيمة المضافة'] for x in due_list]):,.0f} ﷼ - عدد الأقساط: {len(due_list)}")
    else:
        st.info("لا توجد إيجارات مستحقة قادمة")
    st.markdown("<div class='table-title-2'>⚠️ جدول رقم 2: الإيجارات المتأخرة - مرتبة حسب تاريخ الاستحقاق الأقدم</div>", unsafe_allow_html=True)
    if late_list:
        df2 = pd.DataFrame([{k:v for k,v in x.items() if k != "_sort"} for x in late_list])
        st.dataframe(df2, use_container_width=True, hide_index=True, height=min(400, 60 + len(df2)*35))
        st.caption(f"إجمالي المتأخر (الباقي فقط): {sum([x['قيمة الإيجار شامل ضريبة القيمة المضافة'] for x in late_list]):,.0f} ﷼ - عدد الأقساط: {len(late_list)}")
    else:
        st.info("لا توجد إيجارات متأخرة - ممتاز")
    st.markdown("<div class='table-title-3'>📄 جدول رقم 3: تواريخ انتهاء العقود - مرتبة حسب الأقرب انتهاء</div>", unsafe_allow_html=True)
    if contract_list:
        df3 = pd.DataFrame([{k:v for k,v in x.items() if k != "_sort"} for x in contract_list])
        st.dataframe(df3, use_container_width=True, hide_index=True, height=min(400, 60 + len(df3)*35))
        st.caption("لو المدة بالسالب معناه العقد انتهى من كام يوم، ولو بالموجب معناه باقي كام يوم ويخلص")
    else:
        st.info("لا توجد عقود مسجلة")

elif page=="tenants":
    st.title("👥 كل المستأجرين")
    with st.form("add_tenant"):
        col1,col2 = st.columns(2)
        name = col1.text_input("الاسم التجاري *"); agent = col2.text_input("المفوض"); id_number = col1.text_input("الهوية"); phone = col2.text_input("الجوال"); prop = col1.text_input("العقار / المحل"); rent = col2.number_input("الإيجار", min_value=0.0, step=100.0); tax = col1.number_input("الضريبة", min_value=0.0, step=100.0); typ = col2.selectbox("نوع الإيجار", ["شهري","ربع سنوي","نصف سنوي","سنوي"]); start = col1.date_input("بداية العقد", value=date.today()); dur = col2.number_input("مدة العقد (بالشهور)", min_value=1, value=12); meter = col1.text_input("عداد الكهرباء"); services = col2.text_input("الخدمات")
        if st.form_submit_button("💾 حفظ المستأجر"):
            if name:
                total = rent + tax; end = start + relativedelta(months=int(dur))
                c = conn(); cur = c.execute("INSERT INTO tenants (name,agent,id_number,phone,property,rent,tax,total,type,start_date,end_date,meter,services,duration) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (name,agent,id_number,phone,prop,rent,tax,total,typ,str(start),str(end),meter,services,dur)); tid = cur.lastrowid
                months = 1 if typ=="شهري" else 3 if typ=="ربع سنوي" else 6 if typ=="نصف سنوي" else 12; d = start
                for i in range(int(dur)//months):
                    c.execute("INSERT INTO installments (tenant_id,due_date,amount,paid_amount,status) VALUES (?,?,?,0,'مستحق')", (tid, str(d), total)); d += relativedelta(months=months)
                c.commit(); c.close(); st.success("تم الحفظ"); st.rerun()
            else: st.error("اكتب اسم المستأجر")
    st.write("---"); st.subheader("📋 كل المستأجرين - تحت كل مستأجر 3 ازرار واضحة")
    search = st.text_input("🔍 بحث", "")
    filt = [t for t in tenants if search.lower() in (t["name"] or "").lower() or search.lower() in (t["property"] or "").lower()] if search else tenants
    for t in filt: tenant_card(t)
    st.write("---"); st.subheader("📊 جدول موسع - كل المستأجرين")
    if filt:
        df = pd.DataFrame([{"الاسم التجاري":x["name"],"المفوض":x["agent"],"الهوية":x["id_number"],"الجوال":x["phone"],"نوع الإيجار":x["type"],"الإيجار":x["rent"],"الضريبة":x["tax"],"الإجمالي":x["total"],"بداية العقد":x["start_date"],"نهاية العقد":x["end_date"],"عداد الكهرباء":x["meter"],"الخدمات":x["services"] or "لا يوجد خدمات"} for x in filt])
        st.dataframe(df, use_container_width=True, hide_index=True, height=500)
        st.download_button("📥 تصدير Excel", df.to_csv(index=False).encode('utf-8-sig'), "tenants.csv", use_container_width=True)

elif page=="receipt":
    st.title("🧾 سند قبض جديد")
    if not tenants: st.warning("أضف مستأجر أولاً")
    else:
        tmap = {f"{t['name']} - {t['property'] or ''}": t["id"] for t in tenants}
        sel = st.selectbox("اختر المستأجر", list(tmap.keys())); tid = tmap[sel]
        c_tmp = conn(); tmp_rows = c_tmp.execute("SELECT amount, paid_amount, due_date, status FROM installments WHERE tenant_id=? AND status IN ('مستحق','مسدد جزئي') ORDER BY due_date ASC", (tid,)).fetchall(); c_tmp.close()
        if tmp_rows:
            tot_rem = sum([r["amount"] - (r["paid_amount"] or 0) for r in tmp_rows])
            st.warning(f"إجمالي الباقي: {tot_rem:,.0f} ﷼ - أقدم قسط: {tmp_rows[0]['due_date']} - باقيه: {tmp_rows[0]['amount'] - (tmp_rows[0]['paid_amount'] or 0):,.0f} ﷼")
        c1,c2 = st.columns(2)
        amount = c1.number_input("المبلغ", min_value=0.0, step=100.0)
        method = c2.selectbox("طريقة السند", ["منصة إيجار","تحويل على الحساب الشخصي","نقدي","تحويل بنكي","شبكة","شيك"])
        rdate = st.date_input("التاريخ", value=date.today())
        c3,c4 = st.columns(2)
        invoice_no = c3.text_input("رقم الفاتورة")
        is_invoice = c4.selectbox("فاتورة؟", ["لا","نعم"])
        pay_kind = c3.selectbox("كامل / دفعة", ["كامل الإيجار","دفعة من الإيجار"])
        payer = c4.text_input("المسدد", value=sel.split(" - ")[0])
        notes = st.text_input("ملاحظات")
        if st.button("💾 حفظ سند القبض", use_container_width=True):
            c = conn(); c.execute("INSERT INTO receipts (tenant_id,amount,date,method,notes,invoice_no,is_invoice,pay_kind,payer) VALUES (?,?,?,?,?,?,?,?,?)", (tid,amount,str(rdate),method,notes,invoice_no,is_invoice,pay_kind,payer))
            remaining_pay = amount; rows = c.execute("SELECT * FROM installments WHERE tenant_id=? AND status IN ('مستحق','مسدد جزئي') ORDER BY due_date ASC", (tid,)).fetchall()
            for r in rows:
                if remaining_pay <= 0: break
                already = r["paid_amount"] or 0; need = r["amount"] - already; pay_now = min(need, remaining_pay); new_paid = already + pay_now
                new_status = "مدفوع" if new_paid >= r["amount"] - 0.01 else "مسدد جزئي"
                c.execute("UPDATE installments SET paid_amount=?, status=? WHERE id=?", (new_paid, new_status, r["id"])); remaining_pay -= pay_now
            c.commit(); c.close(); st.success(f"تم حفظ {amount} ﷼"); st.rerun()
        st.write("---"); st.subheader("📋 سندات القبض السابقة - تحت كل سند زرار تعديل وحذف")
        for r in receipts: receipt_card(r)
        if receipts:
            st.write("---"); st.subheader("📊 جدول موسع - السندات السابقة")
            df = pd.DataFrame([{"رقم الفاتورة":x["invoice_no"] or "","فاتورة؟":x["is_invoice"] or "","المبلغ":x["amount"],"تاريخ السند":x["date"],"طريقة السند":x["method"],"كامل / دفعة":x["pay_kind"] or "","المسدد":x["payer"] or x["name"],"المستأجر":x["name"]} for x in receipts])
            st.dataframe(df, use_container_width=True, hide_index=True, height=500)
            st.download_button("📥 تصدير كل السندات Excel", df.to_csv(index=False).encode('utf-8-sig'), "receipts.csv", use_container_width=True)

elif page=="installments":
    st.title("📄 العقود والأقساط - جدول موسع")
    if installments:
        show = installments
        if st.session_state.filter_tenant:
            show = [x for x in installments if x["tenant_id"]==st.session_state.filter_tenant]
            if st.button("❌ إلغاء الفلتر - عرض الكل"): st.session_state.filter_tenant=None; st.rerun()
        df = pd.DataFrame([{"رقم القسط":x["id"],"المستأجر":x["name"],"العقار":x["property"],"نوع الإيجار":x["ttype"],"تاريخ الاستحقاق":x["due_date"],"المبلغ الكلي":x["amount"],"المدفوع":x["paid_amount"] or 0,"الباقي":x["remaining"],"الحالة":x["status"]} for x in show])
        st.dataframe(df, use_container_width=True, hide_index=True, height=600)
        st.download_button("⬇️ تصدير Excel", df.to_csv(index=False).encode('utf-8-sig'), "installments.csv", use_container_width=True)
    else: st.info("لا توجد أقساط")

elif page=="reports":
    st.title("📊 التقارير")
    tab1, tab2, tab3 = st.tabs(["✅ المسدد", "⚠️ المتأخر", "⏳ المستحق"])
    c = conn()
    paid = c.execute("SELECT i.*, t.name, t.property, (i.amount - IFNULL(i.paid_amount,0)) as remaining FROM installments i JOIN tenants t ON t.id=i.tenant_id WHERE i.status='مدفوع' ORDER BY due_date DESC").fetchall()
    late = c.execute("SELECT i.*, t.name, t.property, (i.amount - IFNULL(i.paid_amount,0)) as remaining, CAST(julianday('now') - julianday(i.due_date) AS INTEGER) as days_late FROM installments i JOIN tenants t ON t.id=i.tenant_id WHERE i.status IN ('مستحق','مسدد جزئي') AND i.due_date < date('now') ORDER BY due_date").fetchall()
    due = c.execute("SELECT i.*, t.name, t.property, (i.amount - IFNULL(i.paid_amount,0)) as remaining FROM installments i JOIN tenants t ON t.id=i.tenant_id WHERE i.status IN ('مستحق','مسدد جزئي') AND i.due_date >= date('now') ORDER BY due_date").fetchall()
    c.close()
    with tab1:
        st.metric("إجمالي المسدد", f"{sum([r['amount'] for r in paid]):,.0f} ﷼")
        if paid:
            df = pd.DataFrame([{"المستأجر":r["name"],"العقار":r["property"],"الاستحقاق":r["due_date"],"المبلغ":r["amount"],"المدفوع":r["paid_amount"],"الحالة":r["status"]} for r in paid]); st.dataframe(df, use_container_width=True, hide_index=True, height=500)
        else: st.info("لا يوجد مسدد")
    with tab2:
        st.metric("إجمالي المتأخر (الباقي فقط)", f"{sum([r['remaining'] for r in late]):,.0f} ﷼")
        if late:
            df = pd.DataFrame([{"المستأجر":r["name"],"العقار":r["property"],"الاستحقاق":r["due_date"],"المبلغ الكلي":r["amount"],"المدفوع":r["paid_amount"] or 0,"الباقي":r["remaining"],"أيام التأخير":r["days_late"],"الحالة":r["status"]} for r in late]); st.dataframe(df, use_container_width=True, hide_index=True, height=500)
        else: st.info("لا يوجد متأخر")
    with tab3:
        st.metric("إجمالي المستحق (الباقي)", f"{sum([r['remaining'] for r in due]):,.0f} ﷼")
        if due:
            df = pd.DataFrame([{"المستأجر":r["name"],"العقار":r["property"],"الاستحقاق":r["due_date"],"المبلغ الكلي":r["amount"],"المدفوع":r["paid_amount"] or 0,"الباقي":r["remaining"],"الحالة":r["status"]} for r in due]); st.dataframe(df, use_container_width=True, hide_index=True, height=500)
        else: st.info("لا يوجد مستحق")

elif page=="settings":
    st.title("⚙️ الإعدادات")
    st.info(f"اسم المؤسسة: {COMPANY}")
    st.subheader("💾 النسخة الاحتياطية - مهم جدا تحفظها كل يوم")
    st.warning("⚠️ تنبيه: البرنامج على Streamlit Cloud بيمسح البيانات لو عمل إعادة تشغيل. لازم كل يوم بعد ما تخلص شغل تدوس تحميل نسخة وتحفظها في جهازك.")
    try:
        with open(DB, "rb") as f:
            data = f.read()
        st.download_button("📥 تحميل نسخة من البيانات الآن - rents.db", data, file_name="rents.db", use_container_width=True)
        st.success("دوس على الزرار واحفظ الملف في D: عندك")
    except:
        st.warning("مفيش بيانات لسه - ضيف مستأجر الأول وبعدين هتظهر النسخة")
    st.write("---")
    st.subheader("♻️ استرجاع نسخة قديمة")
    st.caption("لو البيانات اتمسحت، ارفع هنا الملف اللي حفظته قبل كده وهترجع كل حاجة")
    up = st.file_uploader("ارفع ملف rents.db اللي حفظته", type=["db"])
    if up is not None:
        with open(DB, "wb") as f:
            f.write(up.read())
        st.success("تم الاسترجاع! البرنامج هيرجع يشتغل بالبيانات القديمة")
        st.rerun()
