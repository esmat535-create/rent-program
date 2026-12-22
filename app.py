import streamlit as st
import requests
import pandas as pd
from datetime import date, timedelta
import calendar

# ===== إعدادات Supabase - الحفظ التلقائي =====
SUPABASE_URL = "https://kdixxbsnfbjpmjjsyqfv.supabase.co"
SUPABASE_KEY = "sb_publishable_0IqJKOlJCU5bOZhAk-EbQA_4gmRNiOJ"
HEADERS = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json",
    "Prefer": "return=representation"
}

def sb_get(table, params="select=*&order=id.desc"):
    try:
        r = requests.get(f"{SUPABASE_URL}/rest/v1/{table}?{params}", headers=HEADERS, timeout=15)
        return r.json() if r.status_code == 200 else []
    except: return []

def sb_insert(table, data):
    r = requests.post(f"{SUPABASE_URL}/rest/v1/{table}", headers=HEADERS, json=data, timeout=15)
    return r.status_code in [200,201]

def sb_update(table, id, data):
    r = requests.patch(f"{SUPABASE_URL}/rest/v1/{table}?id=eq.{id}", headers=HEADERS, json=data, timeout=15)
    return r.status_code in [200,204]

def sb_delete(table, id):
    r = requests.delete(f"{SUPABASE_URL}/rest/v1/{table}?id=eq.{id}", headers=HEADERS, timeout=15)
    return r.status_code in [200,204]

st.set_page_config(page_title="برنامج الإيجارات - S.A", layout="wide", page_icon="🏠")
st.markdown("<h1 style='text-align:center'>برنامج إدارة الإيجارات 🏠</h1>", unsafe_allow_html=True)
st.success("✅ متصل بقاعدة البيانات السحابية - الحفظ تلقائي")

# ===== جلب البيانات =====
tenants = sb_get("tenants")
installments = sb_get("installments")
receipts = sb_get("receipts")
df_t = pd.DataFrame(tenants) if tenants else pd.DataFrame()
df_i = pd.DataFrame(installments) if installments else pd.DataFrame()
df_r = pd.DataFrame(receipts) if receipts else pd.DataFrame()

menu = st.sidebar.radio("القائمة", ["📊 لوحة التحكم", "👥 المستأجرين", "📅 الأقساط", "🧾 السندات", "⚙️ الإعدادات"])

if menu == "📊 لوحة التحكم":
    c1,c2,c3,c4 = st.columns(4)
    total_due = df_i['amount'].sum() if not df_i.empty and 'amount' in df_i else 0
    total_paid = df_r['amount'].sum() if not df_r.empty and 'amount' in df_r else 0
    c1.metric("إجمالي المستحق", f"{total_due:,.0f}")
    c2.metric("إجمالي المدفوع", f"{total_paid:,.0f}")
    c3.metric("عدد المستأجرين", len(df_t))
    c4.metric("عدد السندات", len(df_r))
    st.subheader("المستأجرين")
    st.dataframe(df_t, use_container_width=True)

elif menu == "👥 المستأجرين":
    st.subheader("➕ إضافة مستأجر جديد - بيتحفظ تلقائيا")
    with st.form("add_tenant"):
        col1,col2 = st.columns(2)
        with col1:
            name = st.text_input("اسم المستأجر *")
            agent = st.text_input("الوكيل / المفوض")
            id_number = st.text_input("رقم الهوية")
            phone = st.text_input("الجوال")
            prop = st.text_input("العقار")
        with col2:
            rent = st.number_input("الإيجار", min_value=0.0, value=1000.0)
            tax = st.number_input("الضريبة %", min_value=0.0, value=15.0)
            total = rent + (rent*tax/100)
            st.write(f"الإجمالي: {total:,.0f}")
            typ = st.selectbox("النوع", ["سكني","تجاري","أرض","شقة","محل","استراحة"])
            start = st.date_input("تاريخ البداية", date.today())
            duration = st.number_input("المدة بالشهور", min_value=1, value=12)
        meter = st.text_input("رقم العداد")
        services = st.text_input("الخدمات")
        save = st.form_submit_button("💾 حفظ المستأجر - حفظ تلقائي")
        if save:
            if not name:
                st.error("اكتب اسم المستأجر")
            else:
                end = start + timedelta(days=30*duration)
                data = {"name":name,"agent":agent,"id_number":id_number,"phone":phone,"property":prop,"rent":rent,"tax":tax,"total":total,"type":typ,"start_date":str(start),"end_date":str(end),"meter":meter,"services":services,"duration":duration}
                if sb_insert("tenants", data):
                    # توليد الأقساط تلقائيا
                    new_t = sb_get("tenants", "select=*&order=id.desc&limit=1")
                    if new_t:
                        tid = new_t[0]['id']
                        for m in range(duration):
                            due = start + timedelta(days=30*m)
                            sb_insert("installments", {"tenant_id":tid,"due_date":str(due),"amount":total,"paid_amount":0,"status":"مستحق"})
                    st.success("✅ تم الحفظ تلقائيا في السحابة")
                    st.rerun()
                else:
                    st.error("خطأ في الحفظ، حاول تاني")
    st.subheader("قائمة المستأجرين")
    for t in tenants:
        with st.expander(f"{t.get('name')} - {t.get('property')} - {t.get('total',0):,.0f}"):
            st.write(t)
            if st.button(f"🗑️ حذف {t.get('name')}", key=f"del_{t['id']}"):
                sb_delete("tenants", t['id'])
                st.rerun()

elif menu == "📅 الأقساط":
    st.subheader("الأقساط")
    if not df_i.empty:
        # ربط اسم المستأجر
        mp = {t['id']:t.get('name','') for t in tenants}
        df_i['tenant_name'] = df_i['tenant_id'].map(mp)
        st.dataframe(df_i, use_container_width=True)
    else:
        st.info("لا توجد أقساط بعد")

elif menu == "🧾 السندات":
    st.subheader("➕ سند جديد - حفظ تلقائي")
    if tenants:
        t_names = {f"{t['name']} - {t.get('property','')}":t['id'] for t in tenants}
        sel = st.selectbox("اختر المستأجر", list(t_names.keys()))
        with st.form("receipt"):
            amt = st.number_input("المبلغ", min_value=0.0)
            rdate = st.date_input("التاريخ", date.today())
            method = st.selectbox("طريقة الدفع", ["كاش","تحويل","شيك","شبكة"])
            notes = st.text_input("ملاحظات")
            inv = st.text_input("رقم الفاتورة")
            if st.form_submit_button("💾 حفظ السند"):
                if sb_insert("receipts", {"tenant_id":t_names[sel],"amount":amt,"date":str(rdate),"method":method,"notes":notes,"invoice_no":inv,"is_invoice":"لا","pay_kind":"إيجار","payer":sel}):
                    st.success("✅ تم حفظ السند تلقائيا")
                    st.rerun()
    st.subheader("السندات السابقة")
    st.dataframe(df_r, use_container_width=True)

elif menu == "⚙️ الإعدادات":
    st.subheader("الإعدادات")
    st.success("✅ البرنامج الآن يحفظ تلقائيا في Supabase")
    st.write(f"URL: {SUPABASE_URL}")
    st.write("كل ما تدوس حفظ، البيانات بتتحفظ في نفس الثانية ومش بتتمسح.")
    if st.button("🔄 تحديث البيانات"):
        st.rerun()
