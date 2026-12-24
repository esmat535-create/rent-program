import streamlit as st
import pandas as pd
from datetime import date
from dateutil.relativedelta import relativedelta
from supabase import create_client, Client

# ================= الإعدادات =================
st.set_page_config(page_title="نظام إدارة الإيجارات", layout="wide", page_icon="🏠")

SUPABASE_URL = "https://kdixxbsnfbjpmjjsyqfv.supabase.co"
SUPABASE_KEY = "sb_publishable_0IqJKOlJCU5bOZhAk-EbQA_4gmRNiOJ"

@st.cache_resource
def get_supabase():
    return create_client(SUPABASE_URL, SUPABASE_KEY)

supabase = get_supabase()

# ================= دوال مساعدة =================
def load_table(table):
    try:
        res = supabase.table(table).select("*").order("id", desc=False).execute()
        return pd.DataFrame(res.data) if res.data else pd.DataFrame()
    except Exception as e:
        st.error(f"خطأ تحميل {table}: {e}")
        return pd.DataFrame()

def save_tenant(data):
    # محاولة بالحقول الكاملة، ولو فشلت بسبب عمود ناقص نجرب بالمختصر
    try:
        return supabase.table("tenants").insert(data).execute()
    except Exception as e:
        msg = str(e)
        # لو العمود مش موجود، جرب بحقول أساسية فقط
        minimal = {k: v for k, v in data.items() if k in ["name","phone","national_id","unit","rent_amount","contract_start","contract_end","payment_type","status"]}
        try:
            return supabase.table("tenants").insert(minimal).execute()
        except Exception as e2:
            raise e2

def get_installments_for_tenant(tenant):
    """حساب الأقساط من بداية العقد - بداية الاحتساب = بداية العقد"""
    try:
        start = pd.to_datetime(tenant.get('contract_start')).date()
    except:
        start = date(2026,10,1)
    freq_map = {"شهري": 1, "3 شهور": 3, "6 شهور": 6, "12 شهر": 12, "سنوي": 12, "ربع سنوي": 3, "نصف سنوي": 6}
    months = freq_map.get(str(tenant.get('payment_type','شهري')), 1)
    try:
        rent = float(tenant.get('rent_amount', 0) or 0)
    except:
        rent = 0
    # لو السداد 3 شهور يبقى القسط = الايجار الشهري * 3
    amount_per_installment = rent * months if months > 1 else rent
    # لو المستخدم مدخل الايجار كقيمة القسط نفسه، هنعتبره كده لو كان كبير - الحل: لو payment_type شهري يبقى rent فقط
    # هنا بنفترض rent_amount هو الايجار الشهري
    installments = []
    current = start
    for i in range(36):
        period_from = current
        period_to = current + relativedelta(months=months) - pd.Timedelta(days=1)
        due_date = current
        installments.append({
            "num": i+1,
            "from": period_from,
            "to": period_to,
            "due": due_date,
            "amount": amount_per_installment,
        })
        current = current + relativedelta(months=months)
    return installments

# ================= تحميل البيانات =================
tenants_df = load_table("tenants")
receipts_df = load_table("receipts")
installments_df = load_table("installments")

# ================= القائمة الجانبية =================
st.sidebar.title("🏠 إدارة الإيجارات")
page = st.sidebar.radio("اذهب إلى", ["🏠 لوحة التحكم", "👤 كارت المستأجر", "🧾 سندات القبض", "⚙️ الإعدادات"])

# ================= لوحة التحكم =================
if page == "🏠 لوحة التحكم":
    st.title("🏠 لوحة التحكم")
    c1, c2, c3 = st.columns(3)
    with c1: st.metric("إجمالي المستأجرين", len(tenants_df))
    with c2: st.metric("إجمالي السندات", len(receipts_df))
    with c3:
        total = receipts_df['amount'].sum() if not receipts_df.empty and 'amount' in receipts_df.columns else 0
        st.metric("إجمالي المحصل", f"{total} جنيه")
    st.divider()
    if not tenants_df.empty:
        st.subheader("المستأجرين")
        st.dataframe(tenants_df, use_container_width=True)
    else:
        st.info("لا يوجد مستأجرين بعد - أضف من كارت المستأجر")

# ================= كارت المستأجر =================
elif page == "👤 كارت المستأجر":
    st.title("👤 كارت المستأجر")
    tab1, tab2 = st.tabs(["➕ إضافة مستأجر جديد", "📋 المستأجرين الحاليين"])

    with tab1:
        with st.form("add_tenant"):
            col1, col2 = st.columns(2)
            with col1:
                name = st.text_input("اسم المستأجر *")
                phone = st.text_input("رقم الجوال")
                national_id = st.text_input("رقم الهوية")
                unit = st.text_input("الوحدة / الشقة")
            with col2:
                rent_amount = st.number_input("قيمة الإيجار الشهري", min_value=0.0, step=100.0)
                contract_start = st.date_input("بداية العقد / بداية احتساب الإيجار", value=date(2026,10,1))
                contract_end = st.date_input("نهاية العقد", value=date(2027,9,30))
                payment_type = st.selectbox("نوع السداد", ["شهري", "3 شهور", "6 شهور", "12 شهر"])
            submitted = st.form_submit_button("💾 حفظ المستأجر")
            if submitted:
                if not name:
                    st.error("اكتب اسم المستأجر")
                else:
                    data = {
                        "name": name,
                        "phone": phone,
                        "national_id": national_id,
                        "unit": unit,
                        "rent_amount": rent_amount,
                        "contract_start": str(contract_start),
                        "contract_end": str(contract_end),
                        "payment_type": payment_type,
                        "status": "نشط"
                    }
                    try:
                        save_tenant(data)
                        st.success("✅ تم الحفظ بنجاح")
                        st.rerun()
                    except Exception as e:
                        st.error(f"❌ خطأ في الحفظ: {e}")
                        st.code(str(e))

    with tab2:
        if tenants_df.empty:
            st.info("لا يوجد مستأجرين")
        else:
            for _, tenant in tenants_df.iterrows():
                with st.expander(f"👤 {tenant.get('name','')} - {tenant.get('unit','')} - {tenant.get('rent_amount',0)} جنيه / {tenant.get('payment_type','')}"):
                    st.write(f"**الجوال:** {tenant.get('phone','')}")
                    st.write(f"**بداية العقد:** {tenant.get('contract_start','')}")
                    st.write(f"**نهاية العقد:** {tenant.get('contract_end','')}")
                    st.write(f"**نوع السداد:** {tenant.get('payment_type','')}")
                    # عرض الأقساط القادمة
                    insts = get_installments_for_tenant(tenant)
                    st.write("**الأقساط القادمة (محسوبة من بداية العقد):**")
                    # الأقساط المدفوعة
                    tenant_receipts = receipts_df[receipts_df['tenant_id']==tenant['id']] if not receipts_df.empty and 'tenant_id' in receipts_df.columns else pd.DataFrame()
                    paid_froms = set()
                    if not tenant_receipts.empty and 'period_from' in tenant_receipts.columns:
                        paid_froms = set(tenant_receipts['period_from'].astype(str).tolist())
                    table_data = []
                    for ins in insts[:6]:
                        is_paid = str(ins['from']) in paid_froms
                        table_data.append({
                            "القسط": ins['num'],
                            "من": str(ins['from']),
                            "إلى": str(ins['to']),
                            "الاستحقاق": str(ins['due']),
                            "المبلغ": ins['amount'],
                            "الحالة": "✅ مدفوع" if is_paid else "⏳ غير مدفوع"
                        })
                    st.table(pd.DataFrame(table_data))
                    # زرار حذف المستأجر
                    if st.button(f"🗑️ حذف المستأجر", key=f"del_tenant_{tenant['id']}"):
                        try:
                            supabase.table("tenants").delete().eq("id", tenant['id']).execute()
                            st.success("تم حذف المستأجر")
                            st.rerun()
                        except Exception as e:
                            st.error(f"خطأ: {e}")

# ================= سندات القبض =================
elif page == "🧾 سندات القبض":
    st.title("🧾 سندات القبض")
    if tenants_df.empty:
        st.warning("أضف مستأجر أولاً")
    else:
        # اختيار المستأجر
        tenant_names = tenants_df['name'].tolist()
        selected_name = st.selectbox("اختر المستأجر", tenant_names)
        tenant_row = tenants_df[tenants_df['name']==selected_name].iloc[0]
        tenant = tenant_row.to_dict()
        st.info(f"الوحدة: {tenant.get('unit','')} | الإيجار الشهري: {tenant.get('rent_amount',0)} | نوع السداد: {tenant.get('payment_type','')} | بداية العقد: {tenant.get('contract_start','')}")

        # حساب القسط التالي غير المدفوع
        insts = get_installments_for_tenant(tenant)
        tenant_receipts = receipts_df[receipts_df['tenant_id']==tenant['id']] if not receipts_df.empty and 'tenant_id' in receipts_df.columns else pd.DataFrame()
        paid_froms = set()
        if not tenant_receipts.empty and 'period_from' in tenant_receipts.columns:
            paid_froms = set(tenant_receipts['period_from'].astype(str).tolist())
        unpaid = [x for x in insts if str(x['from']) not in paid_froms]
        next_inst = unpaid[0] if unpaid else None

        if next_inst:
            st.success(f"**القسط التالي المستحق:**")
            st.write(f"📅 **الفترة من:** {next_inst['from']} **إلى:** {next_inst['to']}")
            st.write(f"📅 **تاريخ الاستحقاق:** {next_inst['due']}")
            st.write(f"💰 **المبلغ المسدد عن هذه الفترة:** {next_inst['amount']} جنيه")

            with st.form("new_receipt"):
                col1, col2 = st.columns(2)
                with col1:
                    amount = st.number_input("المبلغ المسدد", value=float(next_inst['amount']), min_value=0.0)
                    payment_method = st.selectbox("طريقة السداد", ["نقدي", "تحويل بنكي", "شيك", "شبكة"])
                with col2:
                    collection_type = st.selectbox("نوع التحصيل", ["كامل قيمة الإيجار", "دفعة جزئية", "دفعة مقدمة"])
                    receipt_date = st.date_input("تاريخ السند", value=date.today())
                    notes = st.text_input("ملاحظات")
                submit_receipt = st.form_submit_button("🧾 إصدار سند القبض")
                if submit_receipt:
                    payload = {
                        "tenant_id": int(tenant['id']),
                        "amount": float(amount),
                        "period_from": str(next_inst['from']),
                        "period_to": str(next_inst['to']),
                        "due_date": str(next_inst['due']),
                        "payment_method": payment_method,
                        "collection_type": collection_type,
                        "date": str(receipt_date),
                        "notes": notes,
                        "tenant_name": tenant.get('name','')
                    }
                    try:
                        supabase.table("receipts").insert(payload).execute()
                        st.success(f"✅ تم إصدار السند - الفترة من {next_inst['from']} إلى {next_inst['to']} - المبلغ {amount}")
                        st.rerun()
                    except Exception as e:
                        # لو الأعمدة الجديدة مش موجودة، جرب بالقديم
                        try:
                            fallback = {"tenant_id": int(tenant['id']), "amount": float(amount), "payment_method": payment_method, "date": str(receipt_date)}
                            supabase.table("receipts").insert(fallback).execute()
                            st.warning("تم الحفظ بالصيغة القديمة - أضف أعمدة period_from و period_to و due_date في Supabase عشان الفترة تظهر")
                            st.rerun()
                        except Exception as e2:
                            st.error(f"خطأ: {e2}")
                            st.code(str(e2))
        else:
            st.success("كل الأقساط مدفوعة ✅")

        st.divider()
        st.subheader("السندات السابقة - مع الفترة والمبلغ المسدد")
        if tenant_receipts.empty:
            st.info("لا توجد سندات لهذا المستأجر")
        else:
            # عرض الجدول الكامل
            display_rows = []
            for _, r in tenant_receipts.iterrows():
                display_rows.append({
                    "رقم السند": r.get('id',''),
                    "المبلغ المسدد": r.get('amount',0),
                    "الفترة من": r.get('period_from','-'),
                    "الفترة إلى": r.get('period_to','-'),
                    "تاريخ الاستحقاق": r.get('due_date', r.get('date','-')),
                    "طريقة السداد": r.get('payment_method',''),
                    "نوع التحصيل": r.get('collection_type',''),
                    "تاريخ السند": r.get('date','')
                })
            st.dataframe(pd.DataFrame(display_rows), use_container_width=True)

            st.write("**حذف سند:**")
            for _, r in tenant_receipts.iterrows():
                c1, c2, c3, c4, c5, c6 = st.columns([1,2,2,2,2,1])
                with c1: st.write(f"#{r.get('id')}")
                with c2: st.write(f"💰 {r.get('amount',0)}")
                with c3: st.write(f"من {r.get('period_from','-')}")
                with c4: st.write(f"إلى {r.get('period_to','-')}")
                with c5: st.write(f"استحقاق {r.get('due_date','-')}")
                with c6:
                    if st.button("🗑️ حذف", key=f"del_receipt_{r.get('id')}"):
                        try:
                            supabase.table("receipts").delete().eq("id", r.get('id')).execute()
                            st.success("تم حذف السند ✅")
                            st.rerun()
                        except Exception as e:
                            st.error(f"خطأ في الحذف: {e}")

# ================= الإعدادات =================
elif page == "⚙️ الإعدادات":
    st.title("⚙️ الإعدادات")
    st.write(f"عدد المستأجرين: {len(tenants_df)}")
    st.write(f"عدد السندات: {len(receipts_df)}")
    st.info("تأكد أنك عملت في Supabase SQL Editor:")
    st.code("""
GRANT ALL ON tenants TO anon, authenticated, service_role;
GRANT ALL ON installments TO anon, authenticated, service_role;
GRANT ALL ON receipts TO anon, authenticated, service_role;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO anon, authenticated, service_role;
""")
    st.write("وأضفت أعمدة في جدول receipts: period_from (date) - period_to (date) - due_date (date) - collection_type (text) - tenant_name (text) - notes (text)")
