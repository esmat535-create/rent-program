import streamlit as st
import requests, pandas as pd
from datetime import date, timedelta

# ===== Supabase - حفظ تلقائي =====
SUPABASE_URL = "https://kdixxbsnfbjpmjjsyqfv.supabase.co"
SUPABASE_KEY = "sb_publishable_0IqJKOlJCU5bOZhAk-EbQA_4gmRNiOJ"
HEADERS = {"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}", "Content-Type": "application/json", "Prefer": "return=representation"}

def sb_get(t, p="select=*&order=id.desc"):
    try:
        r = requests.get(f"{SUPABASE_URL}/rest/v1/{t}?{p}", headers=HEADERS, timeout=15)
        return r.json() if r.status_code==200 else []
    except: return []
def sb_insert(t,d):
    r=requests.post(f"{SUPABASE_URL}/rest/v1/{t}", headers=HEADERS, json=d, timeout=15)
    return r.status_code in [200,201]
def sb_update(t,i,d):
    r=requests.patch(f"{SUPABASE_URL}/rest/v1/{t}?id=eq.{i}", headers=HEADERS, json=d, timeout=15)
    return r.status_code in [200,204]
def sb_delete(t,i):
    r=requests.delete(f"{SUPABASE_URL}/rest/v1/{t}?id=eq.{i}", headers=HEADERS, timeout=15)
    return r.status_code in [200,204]

TAX_RATE = 0.15

st.set_page_config(page_title="مؤسسة سفر مشيلح الشهرانى - الإيجارات", layout="wide", page_icon="🏠")
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;700;900&display=swap');
* {font-family:'Cairo',sans-serif !important; direction:rtl; text-align:right;}
.card {background:white; padding:18px; border-radius:12px; box-shadow:0 2px 8px rgba(0,0,0,0.08); text-align:center; border:1px solid #eee;}
.card h3 {margin:0; font-size:14px; color:#666;}
.card h2 {margin:5px 0; color:#1e3a5f; font-size:26px;}
.header-blue {background:#4f6df5; color:white; padding:12px 18px; border-radius:10px; font-weight:900; font-size:18px; margin:15px 0 8px 0;}
.header-red {background:#e83e6b; color:white; padding:12px 18px; border-radius:10px; font-weight:900; font-size:18px; margin:15px 0 8px 0;}
.header-green {background:#1e7a4a; color:white; padding:12px 18px; border-radius:10px; font-weight:900; font-size:18px; margin:15px 0 8px 0;}
.stButton>button {background:#1e3a5f; color:white; border-radius:10px; width:100%; font-weight:bold;}
.login-box {background:white; padding:30px; border-radius:15px; box-shadow:0 4px 20px rgba(0,0,0,0.1); max-width:450px; margin:40px auto;}
</style>
""", unsafe_allow_html=True)

# ===== 🔐 تسجيل الدخول =====
USERS = {"safar": "1973", "esmat": "1984"}

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.username = ""

if not st.session_state.logged_in:
    st.markdown("<h1 style='text-align:center'>🏠 مؤسسة سفر مشيلح الشهرانى</h1>", unsafe_allow_html=True)
    st.markdown("<h3 style='text-align:center'>برنامج إدارة الإيجارات</h3>", unsafe_allow_html=True)
    with st.container():
        col1, col2, col3 = st.columns([1,2,1])
        with col2:
            st.markdown("<div class='login-box'>", unsafe_allow_html=True)
            st.markdown("### 🔐 تسجيل الدخول")
            username = st.text_input("اسم المستخدم")
            password = st.text_input("كلمة السر", type="password")
            if st.button("دخول"):
                if username in USERS and USERS[username] == password:
                    st.session_state.logged_in = True
                    st.session_state.username = username
                    st.success(f"أهلاً بك {username} ✅")
                    st.rerun()
                else:
                    st.error("❌ اسم المستخدم أو كلمة السر غلط")
            st.markdown("</div>", unsafe_allow_html=True)
    st.stop()

# ===== بعد الدخول =====
tenants = sb_get("tenants")
installments = sb_get("installments")
receipts = sb_get("receipts")
df_t = pd.DataFrame(tenants) if tenants else pd.DataFrame()
df_i = pd.DataFrame(installments) if installments else pd.DataFrame()
df_r = pd.DataFrame(receipts) if receipts else pd.DataFrame()
tenant_map = {t['id']: t for t in tenants}

with st.sidebar:
    st.markdown("### 🏠 مؤسسة سفر مشيلح الشهرانى")
    st.write(f"أهلاً بك {st.session_state.username} 👋")
    menu = st.radio("القائمة", ["🏠 لوحة التحكم","👥 المستأجرين","🧾 سند قبض","📅 العقود والأقساط","📊 التقارير","⚙️ الإعدادات"])
    if st.button("🚪 تسجيل خروج"):
        st.session_state.logged_in = False
        st.session_state.username = ""
        st.rerun()
    st.caption("نسخة 2026 - ديسمبر | الحفظ تلقائي ✅")

today = date.today()

if menu=="🏠 لوحة التحكم":
    st.markdown(f"### لوحة التحكم <span style='font-size:13px;color:#888'>آخر تحديث في {today}</span>", unsafe_allow_html=True)
    if not df_i.empty:
        df_i['due_date'] = pd.to_datetime(df_i['due_date'], errors='coerce')
        df_i['amount'] = pd.to_numeric(df_i['amount'], errors='coerce').fillna(0)
        df_i['paid_amount'] = pd.to_numeric(df_i['paid_amount'], errors='coerce').fillna(0)
        df_i['remaining'] = df_i['amount'] - df_i['paid_amount']
        total_due_remaining = df_i['remaining'].sum()
        overdue_df = df_i[(df_i['due_date'].dt.date < today) & (df_i['remaining'] > 0)].copy()
        overdue_remaining = overdue_df['remaining'].sum()
    else:
        total_due_remaining = 0; overdue_remaining = 0; overdue_df = pd.DataFrame()
    total_collected = pd.to_numeric(df_r['amount'], errors='coerce').sum() if not df_r.empty and 'amount' in df_r else 0
    c1,c2,c3 = st.columns(3)
    with c1: st.markdown(f"<div class='card'><h3>إجمالي المستحق (الباقي)</h3><h2>{total_due_remaining:,.0f} ريال</h2></div>", unsafe_allow_html=True)
    with c2: st.markdown(f"<div class='card'><h3>المحصل</h3><h2>{total_collected:,.0f} ريال</h2></div>", unsafe_allow_html=True)
    with c3: st.markdown(f"<div class='card'><h3>المتأخر (الباقي فقط)</h3><h2>{overdue_remaining:,.0f} ريال</h2></div>", unsafe_allow_html=True)

    st.markdown("<div class='header-blue'>📋 جدول رقم 1: الإيجارات المستحقة - مرتبة حسب تاريخ الاستحقاق الأقرب</div>", unsafe_allow_html=True)
    if not df_i.empty:
        upcoming = df_i[(df_i['due_date'].dt.date >= today) & (df_i['remaining'] > 0)].copy().sort_values('due_date')
        if not upcoming.empty:
            rows=[]
            for _,r in upcoming.iterrows():
                t = tenant_map.get(r.get('tenant_id'), {})
                rows.append({"المستأجر":t.get('name',''),"العقار":t.get('property',''),"الجوال":t.get('phone',''),"تاريخ الاستحقاق":str(r['due_date'].date()),"المبلغ":f"{r['amount']:,.0f}","المدفوع":f"{r['paid_amount']:,.0f}","المتبقي":f"{r['remaining']:,.0f}","الحالة":r.get('status','')})
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        else: st.info("لا توجد إيجارات مستحقة قادمة")
    else: st.info("لا توجد إيجارات مستحقة قادمة")

    st.markdown("<div class='header-red'>⚠️ جدول رقم 2: الإيجارات المتأخرة - مرتبة حسب تاريخ الاستحقاق الأقدم</div>", unsafe_allow_html=True)
    if not overdue_df.empty:
        overdue_sorted = overdue_df.sort_values('due_date')
        rows=[]
        for _,r in overdue_sorted.iterrows():
            t = tenant_map.get(r.get('tenant_id'), {})
            days_late = (today - r['due_date'].date()).days
            rows.append({"المستأجر":t.get('name',''),"العقار":t.get('property',''),"الجوال":t.get('phone',''),"تاريخ الاستحقاق":str(r['due_date'].date()),"متأخر منذ":f"{days_late} يوم","المبلغ":f"{r['amount']:,.0f}","المتبقي":f"{r['remaining']:,.0f}"})
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else: st.info("لا توجد إيجارات متأخرة - ممتاز")

    st.markdown("<div class='header-green'>📅 جدول رقم 3: تواريخ انتهاء العقود - مرتبة حسب الأقرب انتهاء</div>", unsafe_allow_html=True)
    if not df_t.empty and 'end_date' in df_t:
        df_t2 = df_t.copy()
        df_t2['end_date_dt'] = pd.to_datetime(df_t2['end_date'], errors='coerce')
        df_t2 = df_t2.dropna(subset=['end_date_dt']).sort_values('end_date_dt')
        rows=[]
        for _,t in df_t2.iterrows():
            end_d = t['end_date_dt'].date()
            days_left = (end_d - today).days
            status = "🔴 منتهي" if days_left < 0 else "🟡 يقترب - أقل من 30 يوم" if days_left <= 30 else "🟢 ساري"
            rows.append({"المستأجر":t.get('name',''),"العقار":t.get('property',''),"الجوال":t.get('phone',''),"تاريخ البداية":str(t.get('start_date','')),"تاريخ انتهاء العقد":str(end_d),"المتبقي":f"{days_left} يوم" if days_left>=0 else f"منتهي منذ {-days_left} يوم","الحالة":status})
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else: st.info("لا توجد عقود مسجلة")

elif menu=="👥 المستأجرين":
    st.subheader("➕ إضافة مستأجر جديد")
    with st.form("add_tenant", clear_on_submit=True):
        c1,c2,c3 = st.columns(3)
        with c1:
            name=st.text_input("اسم المستأجر *"); agent=st.text_input("الوكيل / المفوض"); idn=st.text_input("رقم الهوية")
        with c2:
            phone=st.text_input("الجوال"); prop=st.text_input("العقار / الشقة"); typ=st.selectbox("النوع",["سكني","تجاري","شقة","محل","استراحة","أرض"])
        with c3:
            rent=st.number_input("الإيجار الشهري (بدون ضريبة)",0.0,1000000.0,1000.0, step=100.0)
            duration=st.number_input("المدة (شهر)",1,120,12)
            start=st.date_input("تاريخ بداية العقد",date.today())
        tax_amount = rent * TAX_RATE
        total_with_tax = rent + tax_amount
        auto_end = start + timedelta(days=30*int(duration))
        st.info(f"🧮 الضريبة 15% تلقائيا = {tax_amount:,.2f} ريال | الإجمالي مع الضريبة = {total_with_tax:,.2f} ريال")
        c4,c5,c6 = st.columns(3)
        with c4: end_date_input = st.date_input("📅 تاريخ انتهاء العقد", value=auto_end)
        with c5: meter=st.text_input("رقم العداد")
        with c6: services=st.text_input("الخدمات")
        if st.form_submit_button("💾 حفظ المستأجر - حفظ تلقائي"):
            if not name: st.error("اكتب اسم المستأجر")
            else:
                ok=sb_insert("tenants",{"name":name,"agent":agent,"id_number":idn,"phone":phone,"property":prop,"rent":float(rent),"tax":15.0,"total":float(total_with_tax),"type":typ,"start_date":str(start),"end_date":str(end_date_input),"meter":meter,"services":services,"duration":int(duration)})
                if ok:
                    nt=sb_get("tenants","select=*&order=id.desc&limit=1")
                    if nt:
                        tid=nt[0]['id']
                        for m in range(int(duration)):
                            due=start+timedelta(days=30*m)
                            sb_insert("installments",{"tenant_id":tid,"due_date":str(due),"amount":float(total_with_tax),"paid_amount":0,"status":"مستحق"})
                    st.success(f"✅ تم الحفظ | انتهاء العقد: {end_date_input} | الإجمالي: {total_with_tax:,.0f}"); st.rerun()
                else: st.error("خطأ في الحفظ")
    st.subheader("قائمة المستأجرين")
    search=st.text_input("🔍 بحث بالاسم أو العقار أو الجوال")
    for t in tenants:
        if search and search not in str(t.get('name','')) and search not in str(t.get('property','')) and search not in str(t.get('phone','')): continue
        with st.expander(f"👤 {t.get('name')} | {t.get('property')} | الإجمالي: {t.get('total',0):,.0f} | ينتهي: {t.get('end_date','')}"):
            st.write(f"**الوكيل:** {t.get('agent')} | **الهوية:** {t.get('id_number')} | **الجوال:** {t.get('phone')}")
            st.write(f"**البداية:** {t.get('start_date')} | **الانتهاء:** {t.get('end_date')} | **الإيجار:** {t.get('rent')} | **الضريبة:** 15% | **الإجمالي:** {t.get('total')}")
            st.write(f"**النوع:** {t.get('type')} | **العداد:** {t.get('meter')} | **الخدمات:** {t.get('services')}")
            if st.button(f"🗑️ حذف {t.get('name')}", key=f"del{t['id']}"):
                sb_delete("tenants", t['id']); st.rerun()

elif menu=="🧾 سند قبض":
    st.subheader("🧾 سند قبض جديد")
    if tenants:
        names={f"{t['name']} - {t.get('property','')}":t['id'] for t in tenants}
        sel=st.selectbox("المستأجر", list(names.keys()))
        with st.form("rec"):
            c1,c2=st.columns(2)
            with c1: amt=st.number_input("المبلغ",0.0); rdate=st.date_input("التاريخ",date.today())
            with c2: method=st.selectbox("طريقة الدفع",["كاش","تحويل","شيك","شبكة"]); inv=st.text_input("رقم الفاتورة")
            notes=st.text_input("البيان / ملاحظات"); payer=st.text_input("المستلم من", sel.split(" - ")[0])
            if st.form_submit_button("💾 حفظ السند"):
                if sb_insert("receipts",{"tenant_id":names[sel],"amount":amt,"date":str(rdate),"method":method,"notes":notes,"invoice_no":inv,"is_invoice":"نعم" if inv else "لا","pay_kind":"إيجار","payer":payer}):
                    st.success("✅ تم حفظ السند تلقائيا"); st.rerun()
    st.subheader("السندات السابقة")
    if not df_r.empty: st.dataframe(df_r, use_container_width=True, hide_index=True)

elif menu=="📅 العقود والأقساط":
    st.subheader("📅 العقود والأقساط")
    if tenants:
        mp={t['id']:t.get('name','') for t in tenants}
        sel=st.selectbox("المستأجر", ["الكل"]+list(mp.values()))
        for ins in installments:
            tname=mp.get(ins.get('tenant_id'),"")
            if sel!="الكل" and tname!=sel: continue
            with st.expander(f"{tname} | استحقاق: {ins.get('due_date')} | المبلغ: {ins.get('amount',0):,.0f} | المدفوع: {ins.get('paid_amount',0):,.0f} | {ins.get('status','')}"):
                pay=st.number_input("مبلغ الدفع",0.0, float(ins.get('amount',0)), key=f"p{ins['id']}")
                if st.button("💰 تسجيل دفع", key=f"pay{ins['id']}"):
                    new_paid=float(ins.get('paid_amount',0))+pay
                    new_status="مدفوع" if new_paid>=float(ins.get('amount',0)) else "مدفوع جزئي"
                    sb_update("installments", ins['id'], {"paid_amount":new_paid,"status":new_status})
                    sb_insert("receipts",{"tenant_id":ins.get('tenant_id'),"amount":pay,"date":str(date.today()),"method":"كاش","notes":f"دفعة قسط {ins.get('due_date')}","invoice_no":"","is_invoice":"لا","pay_kind":"إيجار","payer":tname})
                    st.success("✅ تم الدفع"); st.rerun()
    else: st.info("أضف مستأجر أولا")

elif menu=="📊 التقارير":
    st.subheader("📊 التقارير")
    if not df_r.empty: st.dataframe(df_r, use_container_width=True)
    if not df_i.empty: st.dataframe(df_i, use_container_width=True)

elif menu=="⚙️ الإعدادات":
    st.subheader("⚙️ الإعدادات")
    st.success("✅ متصل بـ Supabase - الحفظ تلقائي")
    st.write(f"**المستخدم الحالي:** {st.session_state.username}")
    st.write("**الضريبة:** 15% ثابتة وتحسب تلقائيا")
    if st.button("🔄 تحديث"): st.rerun()
