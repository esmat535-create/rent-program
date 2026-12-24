import streamlit as st
import pandas as pd
from datetime import date
from dateutil.relativedelta import relativedelta
from supabase import create_client

st.set_page_config(page_title="نظام إدارة الإيجارات", layout="wide", page_icon="🏠")

# تنسيق عربي RTL
st.markdown("""
<style>
html, body, [class*="css"] { direction: rtl; text-align: right; font-family: Tahoma, Arial, sans-serif; }
section[data-testid="stSidebar"] { direction: rtl; text-align: right; }
.stRadio label, .stSelectbox label, .stTextInput label, .stNumberInput label, .stDateInput label { text-align: right; width: 100%; }
div[data-testid="stMetric"] { background:#f8f9fa; border:1px solid #e5e7eb; border-radius:12px; padding:15px; text-align:center; }
</style>
""", unsafe_allow_html=True)

SUPABASE_URL = "https://kdixxbsnfbjpmjjsyqfv.supabase.co"
SUPABASE_KEY = "sb_publishable_0IqJKOlJCU5bOZhAk-EbQA_4gmRNiOJ"
CURRENCY = "ريال سعودي"

@st.cache_resource
def get_supabase():
    return create_client(SUPABASE_URL, SUPABASE_KEY)

supabase = get_supabase()

def load_table(table):
    try:
        res = supabase.table(table).select("*").order("id").execute()
        return pd.DataFrame(res.data) if res.data else pd.DataFrame()
    except Exception as e:
        st.error(f"خطأ تحميل {table}: {e}")
        return pd.DataFrame()

def get_installments(tenant):
    try:
        start = pd.to_datetime(tenant.get('contract_start')).date()
    except:
        start = date(2026, 10, 1)
    freq = {"شهري": 1, "3 شهور": 3, "6 شهور": 6, "12 شهر": 12, "سنوي": 12}
    months = freq.get(str(tenant.get('payment_type', 'شهري')), 1)
    rent = float(tenant.get('rent_amount', 0) or 0)
    amount = rent * months
    result, current = [], start
    for i in range(36):
        result.append({
            "num": i + 1,
            "from": current,
            "to": current + relativedelta(months=months) - pd.Timedelta(days=1),
            "due": current,
            "amount": amount
        })
        current = current + relativedelta(months=months)
    return result

tenants_df = load_table("tenants")
receipts_df = load_table("receipts")

st.sidebar.title("🏠 إدارة الإيجارات")
page = st.sidebar.radio("اذهب إلى", ["🏠 لوحة التحكم", "👤 كارت المستأجر", "🧾 سندات القبض", "⚙️ الإعدادات"])

if page == "🏠 لوحة التحكم":
    st.title("🏠 لوحة التحكم")
    c1, c2, c3 = st.columns(3)
    c1.metric("إجمالي المستأجرين", len(tenants_df))
    c2.metric("إجمالي السندات", len(receipts_df))
    total = receipts_df['amount'].sum() if not receipts_df.empty and 'amount' in receipts_df else 0
    c3.metric("إجمالي المحصل", f"{total:,.0f} {CURRENCY}")
    st.divider()
    if not tenants_df.empty:
        st.subheader("المستأجرين")
        st.dataframe(tenants_df, use_container_width=True)
    else:
        st.info("لا يوجد مستأجرين بعد - أضف من كارت المستأجر")

elif page == "👤 كارت المستأجر":
    st.title("👤 كارت المستأجر")
    tab1, tab2 = st.tabs(["➕ إضافة مستأجر جديد", "📋 المستأجرين الحاليين"])
    with tab1:
        with st.form("add_tenant"):
            c1, c2 = st.columns(2)
            with c1:
                name = st.text_input("اسم المستأجر *")
                phone = st.text_input("رقم الجوال")
                national_id = st.text_input("رقم الهوية")
                unit = st.text_input("الوحدة / الشقة")
            with c2:
                rent_amount = st.number_input(f"قيمة الإيجار الشهري ({CURRENCY})", min_value=0.0, step=100.0)
                contract_start = st.date_input("بداية العقد / بداية احتساب الإيجار", value=date(2026, 10, 1))
                contract_end = st.date_input("نهاية العقد", value=date(2027, 9, 30))
                payment_type = st.selectbox("نوع السداد", ["شهري", "3 شهور", "6 شهور", "12 شهر"])
            if st.form_submit_button("💾 حفظ المستأجر"):
                if not name:
                    st.error("اكتب اسم المستأجر")
                else:
                    data = {"name": name, "phone": phone, "national_id": national_id, "unit": unit,
                            "rent_amount": rent_amount, "contract_start": str(contract_start),
                            "contract_end": str(contract_end), "payment_type": payment_type, "status": "نشط"}
                    try:
                        supabase.table("tenants").insert(data).execute()
                        st.success("✅ تم الحفظ بنجاح")
                        st.rerun()
                    except Exception as e:
                        st.error(f"❌ خطأ في الحفظ: {e}")
    with tab2:
        if tenants_df.empty:
            st.info("لا يوجد مستأجرين")
        else:
            for _, tenant in tenants_df.iterrows():
                with st.expander(f"👤 {tenant.get('name','')} - {tenant.get('unit','')} - {tenant.get('rent_amount',0)} {CURRENCY} / {tenant.get('payment_type','')}"):
                    st.write(f"**الجوال:** {tenant.get('phone','')} | **بداية العقد:** {tenant.get('contract_start','')} | **نهاية العقد:** {tenant.get('contract_end','')}")
                    tenant_receipts = receipts_df[receipts_df['tenant_id'] == tenant['id']] if not receipts_df.empty and 'tenant_id' in receipts_df else pd.DataFrame()
                    paid = set(tenant_receipts['period_from'].astype(str)) if not tenant_receipts.empty and 'period_from' in tenant_receipts else set()
                    rows = [{"القسط": x['num'], "من": str(x['from']), "إلى": str(x['to']), "الاستحقاق": str(x['due']),
                             f"المبلغ ({CURRENCY})": x['amount'], "الحالة": "✅ مدفوع" if str(x['from']) in paid else "⏳ غير مدفوع"}
                            for x in get_installments(tenant)[:6]]
                    st.table(pd.DataFrame(rows))
                    if st.button("🗑️ حذف المستأجر", key=f"del_t_{tenant['id']}"):
                        supabase.table("tenants").delete().eq("id", tenant['id']).execute()
                        st.rerun()

elif page == "🧾 سندات القبض":
    st.title("🧾 سندات القبض")
    if tenants_df.empty:
        st.warning("أضف مستأجر أولاً")
    else:
        selected = st.selectbox("اختر المستأجر", tenants_df['name'].tolist())
        tenant = tenants_df[tenants_df['name'] == selected].iloc[0].to_dict()
        st.info(f"الوحدة: {tenant.get('unit','')} | الإيجار الشهري: {tenant.get('rent_amount',0)} {CURRENCY} | نوع السداد: {tenant.get('payment_type','')} | بداية العقد: {tenant.get('contract_start','')}")
        tenant_receipts = receipts_df[receipts_df['tenant_id'] == tenant['id']] if not receipts_df.empty and 'tenant_id' in receipts_df else pd.DataFrame()
        paid = set(tenant_receipts['period_from'].astype(str)) if not tenant_receipts.empty and 'period_from' in tenant_receipts else set()
        unpaid = [x for x in get_installments(tenant) if str(x['from']) not in paid]
        if unpaid:
            nxt = unpaid[0]
            st.success(f"القسط التالي: الفترة من {nxt['from']} إلى {nxt['to']} | الاستحقاق {nxt['due']} | المبلغ {nxt['amount']:,.0f} {CURRENCY}")
            with st.form("receipt"):
                c1, c2 = st.columns(2)
                with c1:
                    amount = st.number_input(f"المبلغ المسدد ({CURRENCY})", value=float(nxt['amount']), min_value=0.0)
                    payment_method = st.selectbox("طريقة السداد", ["نقدي", "تحويل بنكي", "شيك", "شبكة"])
                with c2:
                    collection_type = st.selectbox("نوع التحصيل", ["كامل قيمة الإيجار", "دفعة جزئية", "دفعة مقدمة"])
                    receipt_date = st.date_input("تاريخ السند", value=date.today())
                    notes = st.text_input("ملاحظات")
                if st.form_submit_button("🧾 إصدار سند القبض"):
                    payload = {"tenant_id": int(tenant['id']), "tenant_name": tenant.get('name',''),
                               "amount": float(amount), "period_from": str(nxt['from']), "period_to": str(nxt['to']),
                               "due_date": str(nxt['due']), "payment_method": payment_method,
                               "collection_type": collection_type, "date": str(receipt_date), "notes": notes}
                    try:
                        supabase.table("receipts").insert(payload).execute()
                        st.success("✅ تم إصدار السند")
                        st.rerun()
                    except Exception as e:
                        st.error(f"خطأ: {e}")
                        st.info("تأكد من إضافة أعمدة period_from, period_to, due_date, collection_type, tenant_name, notes في جدول receipts")
        st.divider()
        st.subheader("السندات السابقة")
        if tenant_receipts.empty:
            st.info("لا توجد سندات لهذا المستأجر")
        else:
            rows = [{"رقم السند": r.get('id'), f"المبلغ المسدد ({CURRENCY})": r.get('amount',0),
                     "الفترة من": r.get('period_from','-'), "الفترة إلى": r.get('period_to','-'),
                     "الاستحقاق": r.get('due_date','-'), "طريقة السداد": r.get('payment_method',''),
                     "نوع التحصيل": r.get('collection_type',''), "تاريخ السند": r.get('date','')}
                    for _, r in tenant_receipts.iterrows()]
            st.dataframe(pd.DataFrame(rows), use_container_width=True)
            st.write("**حذف سند:**")
            for _, r in tenant_receipts.iterrows():
                c1, c2, c3, c4, c5 = st.columns([1,2,2,2,1])
                c1.write(f"#{r.get('id')}")
                c2.write(f"💰 {r.get('amount',0)} {CURRENCY}")
                c3.write(f"من {r.get('period_from','-')}")
                c4.write(f"إلى {r.get('period_to','-')}")
                if c5.button("🗑️ حذف", key=f"del_r_{r.get('id')}"):
                    supabase.table("receipts").delete().eq("id", r.get('id')).execute()
                    st.success("تم حذف السند ✅")
                    st.rerun()

elif page == "⚙️ الإعدادات":
    st.title("⚙️ الإعدادات")
    st.write(f"عدد المستأجرين: {len(tenants_df)}")
    st.write(f"عدد السندات: {len(receipts_df)}")
    st.code("GRANT ALL ON tenants, receipts, installments TO anon, authenticated, service_role;")
