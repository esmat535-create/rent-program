import streamlit as st
import requests, pandas as pd
from datetime import date, timedelta

SUPABASE_URL = "https://kdixxbsnfbjpmjjsyqfv.supabase.co"
SUPABASE_KEY = "sb_publishable_0IqJKOlJCU5bOZhAk-EbQA_4gmRNiOJ"
HEADERS = {"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}", "Content-Type": "application/json", "Prefer": "return=representation"}

def sb_get(t, p="select=*&order=id.desc"):
    try:
        r = requests.get(f"{SUPABASE_URL}/rest/v1/{t}?{p}", headers=HEADERS, timeout=15)
        return r.json() if r.status_code==200 else []
    except: return []
def sb_insert_debug(t,d):
    try:
        r=requests.post(f"{SUPABASE_URL}/rest/v1/{t}", headers=HEADERS, json=d, timeout=15)
        return r.status_code in [200,201], r.text[:600], r.status_code
    except Exception as e:
        return False, str(e), 0
def sb_insert(t,d):
    ok,_,_=sb_insert_debug(t,d)
    return ok
def sb_update(t,i,d):
    try:
        r=requests.patch(f"{SUPABASE_URL}/rest/v1/{t}?id=eq.{i}", headers=HEADERS, json=d, timeout=15)
        return r.status_code in [200,204]
    except: return False
def sb_delete(t,i):
    try:
        r=requests.delete(f"{SUPABASE_URL}/rest/v1/{t}?id=eq.{i}", headers=HEADERS, timeout=15)
        return r.status_code in [200,204]
    except: return False

TAX_RATE = 0.15
RENT_TYPES = ["شهري","ربع سنوي","نصف سنوي","سنوي"]
STATUS_LIST = ["مستمر","انتهاء العقد","عدم الرغبة بالتجديد","قضية","استبعاد المستأجر","ممتنع عن السداد","أخرى"]
PAY_METHODS = ["منصة إيجار","تحويل على الحساب الشخصي","السداد نقدا"]
COLLECTED_TYPES = ["كامل قيمة الإيجار","دفعة من الإيجار المستحق","دفعة من إيجارات قديمة"]
BRAND = "مؤسسة سفر مشيلح الشهراني"

st.set_page_config(page_title=f"{BRAND} - الإيجارات", layout="wide", page_icon="🏠")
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
.header-orange {background:#f59e0b; color:white; padding:12px 18px; border-radius:10px; font-weight:900; font-size:18px; margin:15px 0 8px 0;}
.stButton>button {background:#1e3a5f; color:white; border-radius:10px; width:100%; font-weight:bold;}
</style>
""", unsafe_allow_html=True)

USERS = {"safar": "1973", "esmat": "1984"}
if "logged_in" not in st.session_state: st.session_state.logged_in=False; st.session_state.username=""
if "edit_id" not in st.session_state: st.session_state.edit_id=None
if "print_tenant" not in st.session_state: st.session_state.print_tenant=None
if "print_receipt" not in st.session_state: st.session_state.print_receipt=None
if not st.session_state.logged_in:
    st.markdown(f"<h1 style='text-align:center'>🏠 {BRAND}</h1><h3 style='text-align:center'>برنامج متابعة الإيجارات</h3>", unsafe_allow_html=True)
    c1,c2,c3=st.columns([1,2,1])
    with c2:
        u=st.text_input("اسم المستخدم"); p=st.text_input("كلمة السر", type="password")
        if st.button("دخول"):
            if u in USERS and USERS[u]==p:
                st.session_state.logged_in=True; st.session_state.username=u; st.rerun()
            else: st.error("❌ اسم المستخدم أو كلمة السر غلط")
    st.stop()

tenants = sb_get("tenants"); installments = sb_get("installments"); receipts = sb_get("receipts")
df_t = pd.DataFrame(tenants) if tenants else pd.DataFrame()
df_i = pd.DataFrame(installments) if installments else pd.DataFrame()
df_r = pd.DataFrame(receipts) if receipts else pd.DataFrame()
tenant_map = {t['id']: t for t in tenants}
today = date.today()

with st.sidebar:
    st.markdown(f"### 🏠 {BRAND}")
    st.write(f"أهلاً بك {st.session_state.username} 👋")
    menu = st.radio("القائمة", ["🏠 لوحة التحكم","👥 كارت المستأجر","🧾 سند قبض","📅 العقود والأقساط","📊 التقارير","⚙️ الإعدادات"])
    if st.button("🚪 تسجيل خروج"):
        st.session_state.logged_in=False; st.session_state.username=""; st.rerun()

if not df_i.empty:
    df_i['due_date'] = pd.to_datetime(df_i['due_date'], errors='coerce')
    df_i['amount'] = pd.to_numeric(df_i['amount'], errors='coerce').fillna(0)
    df_i['paid_amount'] = pd.to_numeric(df_i['paid_amount'], errors='coerce').fillna(0)
    df_i['remaining'] = df_i['amount'] - df_i['paid_amount']

if menu=="🏠 لوحة التحكم":
    st.markdown(f"### لوحة التحكم <span style='font-size:13px;color:#888'>{today}</span>", unsafe_allow_html=True)
    if not df_i.empty:
        total_due = df_i['remaining'].sum()
        overdue_df = df_i[(df_i['due_date'].dt.date < today) & (df_i['remaining'] > 0)].copy()
        overdue_rem = overdue_df['remaining'].sum()
    else: total_due=0; overdue_rem=0; overdue_df=pd.DataFrame()
    total_collected = pd.to_numeric(df_r['amount'], errors='coerce').sum() if not df_r.empty and 'amount' in df_r else 0
    c1,c2,c3 = st.columns(3)
    with c1: st.markdown(f"<div class='card'><h3>إجمالي المستحق (الباقي)</h3><h2>{total_due:,.0f} ريال</h2></div>", unsafe_allow_html=True)
    with c2: st.markdown(f"<div class='card'><h3>المحصل</h3><h2>{total_collected:,.0f} ريال</h2></div>", unsafe_allow_html=True)
    with c3: st.markdown(f"<div class='card'><h3>المتأخر (الباقي فقط)</h3><h2>{overdue_rem:,.0f} ريال</h2></div>", unsafe_allow_html=True)
    st.markdown("<div class='header-blue'>📋 الإيجارات المستحقة - الأقرب أولاً</div>", unsafe_allow_html=True)
    if not df_i.empty:
        up = df_i[(df_i['due_date'].dt.date >= today) & (df_i['remaining']>0)].copy().sort_values('due_date')
        rows=[]
        for _,r in up.iterrows():
            t=tenant_map.get(r.get('tenant_id'),{})
            name=t.get('commercial_name') or t.get('name','')
            days=(r['due_date'].date()-today).days
            rows.append({"المستأجر":name,"تاريخ الاستحقاق":str(r['due_date'].date()),"المبلغ المستحق":f"{r['remaining']:,.0f}","المدة المتبقية":f"{days} يوم","نوع الإيجار":t.get('rent_type','شهري')})
        if rows: st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        else: st.info("لا توجد مستحقات قادمة")
    st.markdown("<div class='header-red'>⚠️ الإيجارات المتأخرة - الأقدم أولاً</div>", unsafe_allow_html=True)
    if not overdue_df.empty:
        rows=[]
        for _,r in overdue_df.sort_values('due_date').iterrows():
            t=tenant_map.get(r.get('tenant_id'),{})
            name=t.get('commercial_name') or t.get('name','')
            rows.append({"المستأجر":name,"تاريخ الاستحقاق":str(r['due_date'].date()),"المبلغ المستحق":f"{r['remaining']:,.0f}","المدة من الاستحقاق":f"{(today-r['due_date'].date()).days} يوم"})
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else: st.info("لا توجد متأخرات")

elif menu=="👥 كارت المستأجر":
    st.subheader("👥 كارت المستأجر")
    edit_data = None
    if st.session_state.edit_id:
        edit_data = next((t for t in tenants if t['id']==st.session_state.edit_id), None)
        st.info(f"✏️ تعديل: {edit_data.get('commercial_name') or edit_data.get('name','') if edit_data else ''}")
        if st.button("❌ إلغاء التعديل"):
            st.session_state.edit_id=None; st.rerun()
    def gv(k, default=""):
        return edit_data.get(k, default) if edit_data else default
    with st.form("tenant_card", clear_on_submit=False):
        commercial_name = st.text_input("الاسم التجاري للمستأجر *", value=str(gv('commercial_name', gv('name',''))))
        commercial_reg = st.text_input("السجل التجاري", value=str(gv('commercial_reg','')))
        c1,c2,c3 = st.columns(3)
        with c1: representative = st.text_input("ممثل المستأجر", value=str(gv('representative', gv('agent',''))))
        with c2: idn = st.text_input("رقم الهوية", value=str(gv('id_number','')))
        with c3: phone = st.text_input("رقم الجوال", value=str(gv('phone','')))
        rt_idx = RENT_TYPES.index(gv('rent_type','شهري')) if gv('rent_type','شهري') in RENT_TYPES else 0
        rent_type = st.selectbox("نوع الإيجار", RENT_TYPES, index=rt_idx)
        rent_val = float(gv('rent',1000) or 1000)
        rent = st.number_input("قيمة الإيجار بدون الضريبة - للفترة الواحدة", 0.0, 1000000.0, rent_val, step=100.0)
        tax_amount = rent * TAX_RATE; total_with_tax = rent + tax_amount
        cA,cB,cC = st.columns(3)
        with cA: st.text_input("1️⃣ الإيجار بدون ضريبة", value=f"{rent:,.2f}", disabled=True)
        with cB: st.text_input("2️⃣ ضريبة القيمة المضافة 15%", value=f"{tax_amount:,.2f}", disabled=True)
        with cC: st.text_input("3️⃣ إجمالي الإيجار شامل الضريبة", value=f"{total_with_tax:,.2f}", disabled=True)
        c4,c5 = st.columns(2)
        with c4:
            try: s_def = date.fromisoformat(str(gv('start_date', str(today)))) if gv('start_date') else today
            except: s_def = today
            start = st.date_input("بداية العقد", value=s_def)
        with c5:
            try: e_def = date.fromisoformat(str(gv('end_date', str(today+timedelta(days=365))))) if gv('end_date') else today+timedelta(days=365)
            except: e_def = today+timedelta(days=365)
            end_date_input = st.date_input("نهاية العقد", value=e_def)
        duration = st.number_input("المدة (شهر) - لحساب الأقساط", 1, 120, int(gv('duration',12) or 12))
        meter = st.text_input("رقم عداد الكهرباء", value=str(gv('meter','')))
        cur_status = gv('status_note','مستمر')
        st_idx = STATUS_LIST.index(cur_status) if cur_status in STATUS_LIST else 0
        status_note = st.selectbox("حالة المستأجر", STATUS_LIST, index=st_idx)
        tenant_notes = st.text_area("ملاحظات على المستأجر", value=str(gv('tenant_notes','')))
        prop = st.text_input("العقار / الشقة", value=str(gv('property','')))
        b1,b2,b3,b4,b5 = st.columns(5)
        with b1: save_clicked = st.form_submit_button("💾 حفظ البيانات")
        with b2: print_clicked = st.form_submit_button("🖨️ طباعة الكارت")
        with b3: edit_clicked = st.form_submit_button("✏️ تعديل")
        with b4: archive_clicked = st.form_submit_button("📦 أرشفة")
        with b5: delete_clicked = st.form_submit_button("🗑️ حذف")
        if save_clicked:
            if not commercial_name: st.error("اكتب الاسم التجاري للمستأجر")
            else:
                payload = {"name":commercial_name,"commercial_name":commercial_name,"commercial_reg":commercial_reg,"representative":representative,"agent":representative,"id_number":idn,"phone":phone,"rent":float(rent),"tax":15.0,"total":float(total_with_tax),"rent_type":rent_type,"start_date":str(start),"end_date":str(end_date_input),"meter":meter,"status_note":status_note,"tenant_notes":tenant_notes,"property":prop,"duration":int(duration),"type":"تجاري"}
                payload_min = {"name":commercial_name,"agent":representative,"id_number":idn,"phone":phone,"rent":float(rent),"tax":15.0,"total":float(total_with_tax),"rent_type":rent_type,"start_date":str(start),"end_date":str(end_date_input),"meter":meter,"property":prop,"type":"تجاري"}
                payload_micro = {"name":commercial_name,"phone":phone,"rent":float(rent),"total":float(total_with_tax)}
                if edit_data:
                    ok_upd = sb_update("tenants", edit_data['id'], payload)
                    if not ok_upd:
                        ok_upd = sb_update("tenants", edit_data['id'], payload_min)
                    if not ok_upd:
                        ok_upd = sb_update("tenants", edit_data['id'], payload_micro)
                    if ok_upd:
                        st.success("✅ تم تحديث البيانات"); st.session_state.edit_id=None; st.rerun()
                    else: st.error("خطأ في التحديث - تأكد من الأعمدة في Supabase")
                else:
                    ok, err, code = sb_insert_debug("tenants", payload)
                    if not ok:
                        ok, err, code = sb_insert_debug("tenants", payload_min)
                    if not ok:
                        ok, err, code = sb_insert_debug("tenants", payload_micro)
                    if ok:
                        nt=sb_get("tenants","select=*&order=id.desc&limit=1")
                        if nt:
                            tid=nt[0]['id']
                            step = {"شهري":1,"ربع سنوي":3,"نصف سنوي":6,"سنوي":12}[rent_type]
                            num = max(1, int(duration)//step)
                            for m in range(num):
                                due=start+timedelta(days=30*step*m)
                                sb_insert("installments",{"tenant_id":tid,"due_date":str(due),"amount":float(total_with_tax),"paid_amount":0,"status":"مستحق"})
                        st.success(f"✅ تم الحفظ بنجاح | {rent_type} | {num} قسط | الإجمالي {total_with_tax:,.0f}"); st.rerun()
                    else:
                        st.error(f"❌ فشل الحفظ - كود {code}")
                        st.code(err)
                        st.info("انسخ الرسالة اللي فوق دي وابعتهالي")
        if print_clicked:
            st.session_state.print_tenant = {"commercial_name":commercial_name,"commercial_reg":commercial_reg,"representative":representative,"idn":idn,"phone":phone,"rent_type":rent_type,"rent":rent,"tax":tax_amount,"total":total_with_tax,"start":str(start),"end":str(end_date_input),"meter":meter,"status":status_note,"notes":tenant_notes,"property":prop}
        if archive_clicked and edit_data:
            sb_update("tenants", edit_data['id'], {"archived":True}); st.success("📦 تمت الأرشفة"); st.session_state.edit_id=None; st.rerun()
        if delete_clicked and edit_data:
            sb_delete("tenants", edit_data['id']); st.success("🗑️ تم الحذف"); st.session_state.edit_id=None; st.rerun()
    if st.session_state.print_tenant:
        pt = st.session_state.print_tenant
        st.markdown("---")
        st.markdown(f"""
        <div style='border:2px solid #1e3a5f; padding:20px; border-radius:12px; background:white;'>
        <h2 style='text-align:center'>{BRAND} - كارت مستأجر</h2>
        <p><b>الاسم التجاري:</b> {pt['commercial_name']} | <b>السجل التجاري:</b> {pt['commercial_reg']}</p>
        <p><b>ممثل المستأجر:</b> {pt['representative']} | <b>رقم الهوية:</b> {pt['idn']} | <b>الجوال:</b> {pt['phone']}</p>
        <p><b>نوع الإيجار:</b> {pt['rent_type']} | <b>العقار:</b> {pt['property']}</p>
        <p><b>الإيجار بدون ضريبة:</b> {pt['rent']:,.2f} | <b>الضريبة:</b> {pt['tax']:,.2f} | <b>الإجمالي شامل الضريبة:</b> {pt['total']:,.2f}</p>
        <p><b>بداية العقد:</b> {pt['start']} | <b>نهاية العقد:</b> {pt['end']} | <b>عداد الكهرباء:</b> {pt['meter']}</p>
        <p><b>الحالة:</b> {pt['status']} | <b>ملاحظات:</b> {pt['notes']}</p>
        </div>
        """, unsafe_allow_html=True)
        if st.button("🖨️ اطبع الآن - Ctrl+P"): st.markdown("<script>window.print()</script>", unsafe_allow_html=True)
        if st.button("إغلاق الطباعة"): st.session_state.print_tenant=None; st.rerun()
    st.markdown("### قائمة المستأجرين - النشطين")
    search=st.text_input("🔍 بحث بالاسم التجاري أو الجوال")
    for t in tenants:
        if t.get('archived'): continue
        cname = t.get('commercial_name') or t.get('name','')
        if search and search not in str(cname) and search not in str(t.get('phone','')): continue
        with st.expander(f"👤 {cname} | {t.get('property','')} | {t.get('rent_type','شهري')} | الإجمالي: {float(t.get('total',0)):,.0f} | ينتهي: {t.get('end_date','')} | الحالة: {t.get('status_note','')}"):
            st.write(f"**السجل التجاري:** {t.get('commercial_reg')} | **ممثل المستأجر:** {t.get('representative')} | **الهوية:** {t.get('id_number')} | **الجوال:** {t.get('phone')}")
            st.write(f"**الإيجار:** {t.get('rent')} | **الضريبة:** {float(t.get('rent',0))*0.15:,.2f} | **الإجمالي:** {t.get('total')} | **عداد الكهرباء:** {t.get('meter')}")
            st.write(f"**ملاحظات:** {t.get('tenant_notes','')}")
            cc1,cc2,cc3,cc4,cc5 = st.columns(5)
            with cc1:
                if st.button("💾 حفظ", key=f"s{t['id']}"): st.success("محفوظ")
            with cc2:
                if st.button("🖨️ طباعة", key=f"p{t['id']}"):
                    st.session_state.print_tenant={"commercial_name":cname,"commercial_reg":t.get('commercial_reg',''),"representative":t.get('representative',''),"idn":t.get('id_number',''),"phone":t.get('phone',''),"rent_type":t.get('rent_type','شهري'),"rent":float(t.get('rent',0)),"tax":float(t.get('rent',0))*0.15,"total":float(t.get('total',0)),"start":str(t.get('start_date','')),"end":str(t.get('end_date','')),"meter":t.get('meter',''),"status":t.get('status_note',''),"notes":t.get('tenant_notes',''),"property":t.get('property','')}; st.rerun()
            with cc3:
                if st.button("✏️ تعديل", key=f"e{t['id']}"): st.session_state.edit_id=t['id']; st.rerun()
            with cc4:
                if st.button("📦 أرشفة", key=f"a{t['id']}"): sb_update("tenants", t['id'], {"archived":True}); st.rerun()
            with cc5:
                if st.button("🗑️ حذف", key=f"d{t['id']}"): sb_delete("tenants", t['id']); st.rerun()
    st.markdown("### 📦 المؤرشفين")
    for t in tenants:
        if t.get('archived'):
            cname=t.get('commercial_name') or t.get('name','')
            col1,col2=st.columns([4,1])
            with col1: st.write(f"📦 {cname} - {t.get('property','')} - {t.get('status_note','')}")
            with col2:
                if st.button("إلغاء الأرشفة", key=f"un{t['id']}"): sb_update("tenants", t['id'], {"archived":False}); st.rerun()

elif menu=="🧾 سند قبض":
    st.subheader("🧾 سند قبض")
    if tenants:
        active=[t for t in tenants if not t.get('archived')]
        names={f"{t.get('commercial_name') or t.get('name','')} - {t.get('property','')}":t['id'] for t in active}
        sel_name=st.selectbox("اسم المستأجر", list(names.keys()))
        tid=names[sel_name]
        my_insts=[i for i in installments if i.get('tenant_id')==tid]
        due_options=["بدون ربط بقسط - سداد عام"]+[f"{i.get('due_date')} - مبلغ {float(i.get('amount',0)):,.0f} - متبقي {float(i.get('amount',0))-float(i.get('paid_amount',0)):,.0f}" for i in my_insts]
        due_sel=st.selectbox("تاريخ الاستحقاق - اختر القسط المرتبط", due_options)
        due_date_val=""; due_inst=None
        if due_sel!="بدون ربط بقسط - سداد عام":
            due_date_val=due_sel.split(" - ")[0]
            due_inst=next((i for i in my_insts if str(i.get('due_date'))==due_date_val), None)
        with st.form("receipt_form"):
            c1,c2=st.columns(2)
            with c1:
                pay_date=st.date_input("تاريخ السداد", date.today())
                method=st.selectbox("طريقة السداد", PAY_METHODS)
            with c2:
                amt=st.number_input("المبلغ المحصل", 0.0, step=100.0)
                collected_type=st.selectbox("المبلغ المحصل", COLLECTED_TYPES)
            notes=st.text_input("البيان / ملاحظات")
            payer=st.text_input("المستلم من", sel_name.split(" - ")[0])
            b1,b2,b3=st.columns(3)
            with b1: save_r=st.form_submit_button("💾 حفظ")
            with b2: print_r=st.form_submit_button("🖨️ طباعة")
            with b3: export_r=st.form_submit_button("📄 تصدير PDF")
            if save_r or print_r or export_r:
                ok, err, code = sb_insert_debug("receipts",{"tenant_id":tid,"amount":float(amt),"date":str(pay_date),"method":method,"notes":notes,"invoice_no":"","is_invoice":"لا","pay_kind":collected_type,"payer":payer,"collected_type":collected_type,"due_date":due_date_val})
                if not ok:
                    ok, err, code = sb_insert_debug("receipts",{"tenant_id":tid,"amount":float(amt),"date":str(pay_date),"method":method,"notes":notes})
                if ok:
                    if due_inst and amt>0:
                        new_paid=float(due_inst.get('paid_amount',0))+float(amt)
                        new_status="مدفوع" if new_paid>=float(due_inst.get('amount',0)) else "مدفوع جزئي"
                        sb_update("installments", due_inst['id'], {"paid_amount":new_paid,"status":new_status})
                    st.success("✅ تم حفظ السند")
                    if print_r or export_r:
                        st.session_state.print_receipt={"name":sel_name,"date":str(pay_date),"method":method,"amt":amt,"type":collected_type,"due":due_date_val,"notes":notes,"payer":payer}
                    st.rerun()
                else: st.error(f"خطأ في حفظ السند - كود {code}"); st.code(err)
    if st.session_state.print_receipt:
        pr=st.session_state.print_receipt
        st.markdown(f"""
        <div style='border:2px solid #1e7a4a; padding:20px; border-radius:12px; background:white;'>
        <h2 style='text-align:center'>سند قبض - {BRAND}</h2>
        <p><b>اسم المستأجر:</b> {pr['name']} | <b>تاريخ السداد:</b> {pr['date']} | <b>تاريخ الاستحقاق:</b> {pr['due']}</p>
        <p><b>طريقة السداد:</b> {pr['method']} | <b>المبلغ المحصل:</b> {pr['amt']:,.2f} | <b>نوع التحصيل:</b> {pr['type']}</p>
        <p><b>المستلم من:</b> {pr['payer']} | <b>البيان:</b> {pr['notes']}</p>
        </div>
        """, unsafe_allow_html=True)
        if st.button("🖨️ اطبع - Ctrl+P"): st.markdown("<script>window.print()</script>", unsafe_allow_html=True)
        st.info("للتصدير PDF: اضغط اطبع واختار من الطابعة Save as PDF")
        if st.button("إغلاق"): st.session_state.print_receipt=None; st.rerun()
    st.subheader("السندات السابقة")
    if not df_r.empty:
        rows=[]
        for _,r in df_r.iterrows():
            t=tenant_map.get(r.get('tenant_id'),{})
            rows.append({"المستأجر":t.get('commercial_name') or t.get('name',''),"تاريخ السداد":str(r.get('date','')),"تاريخ الاستحقاق":str(r.get('due_date','')),"طريقة السداد":r.get('method',''),"المبلغ":f"{float(r.get('amount',0)):,.0f}","نوع التحصيل":r.get('collected_type') or r.get('pay_kind','')})
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

elif menu=="📅 العقود والأقساط":
    st.subheader("📅 العقود والأقساط")
    if tenants:
        mp={t['id']:(t.get('commercial_name') or t.get('name','')) for t in tenants if not t.get('archived')}
        sel=st.selectbox("المستأجر", ["الكل"]+list(mp.values()))
        for ins in installments:
            tname=mp.get(ins.get('tenant_id'),"")
            if not tname: continue
            if sel!="الكل" and tname!=sel: continue
            with st.expander(f"{tname} | استحقاق: {ins.get('due_date')} | المبلغ: {float(ins.get('amount',0)):,.0f} | المدفوع: {float(ins.get('paid_amount',0)):,.0f} | {ins.get('status','')}"):
                pay=st.number_input("مبلغ الدفع",0.0, float(ins.get('amount',0)), key=f"p{ins['id']}")
                if st.button("💰 تسجيل دفع", key=f"pay{ins['id']}"):
                    new_paid=float(ins.get('paid_amount',0))+pay
                    new_status="مدفوع" if new_paid>=float(ins.get('amount',0)) else "مدفوع جزئي"
                    sb_update("installments", ins['id'], {"paid_amount":new_paid,"status":new_status})
                    sb_insert("receipts",{"tenant_id":ins.get('tenant_id'),"amount":pay,"date":str(date.today()),"method":"السداد نقدا","notes":f"دفعة قسط {ins.get('due_date')}","invoice_no":"","is_invoice":"لا","pay_kind":"دفعة من الإيجار المستحق","payer":tname,"collected_type":"دفعة من الإيجار المستحق","due_date":str(ins.get('due_date'))})
                    st.success("✅ تم الدفع"); st.rerun()
    else: st.info("أضف مستأجر أولا")

elif menu=="📊 التقارير":
    st.subheader("📊 التقارير")
    st.markdown("<div class='header-green'>1️⃣ تقرير الإيجارات المسددة</div>", unsafe_allow_html=True)
    if not df_r.empty:
        rows=[]
        for _,r in df_r.iterrows():
            t=tenant_map.get(r.get('tenant_id'),{})
            ctype=r.get('collected_type') or r.get('pay_kind','')
            is_full = "✅ كامل الإيجار" if ctype=="كامل قيمة الإيجار" else "🟡 دفعة"
            rows.append({"اسم المستأجر":t.get('commercial_name') or t.get('name',''),"تاريخ الاستحقاق":str(r.get('due_date','')),"تاريخ السداد":str(r.get('date','')),"المبلغ المسدد":f"{float(r.get('amount',0)):,.0f}","المسدد":is_full,"نوع التحصيل":ctype,"طريقة السداد":r.get('method','')})
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        st.write(f"**إجمالي المسدد:** {pd.to_numeric(df_r['amount'], errors='coerce').sum():,.0f} ريال")
    else: st.info("لا توجد مسددات")
    st.markdown("<div class='header-blue'>2️⃣ تقرير الإيجارات المستحقة</div>", unsafe_allow_html=True)
    if not df_i.empty:
        due_df=df_i[(df_i['remaining']>0) & (df_i['due_date'].dt.date>=today)].copy().sort_values('due_date')
        rows=[]
        for _,r in due_df.iterrows():
            t=tenant_map.get(r.get('tenant_id'),{})
            days=(r['due_date'].date()-today).days
            rows.append({"اسم المستأجر":t.get('commercial_name') or t.get('name',''),"تاريخ الاستحقاق":str(r['due_date'].date()),"المبلغ المستحق السداد":f"{r['remaining']:,.0f}","المدة بالايام المتبقية على الاستحقاق":f"{days} يوم","نوع الإيجار":t.get('rent_type','شهري')})
        if rows: st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        else: st.info("لا توجد مستحقات قادمة")
    st.markdown("<div class='header-red'>3️⃣ تقرير الإيجارات المتأخرة</div>", unsafe_allow_html=True)
    if not df_i.empty:
        over=df_i[(df_i['due_date'].dt.date<today) & (df_i['remaining']>0)].copy().sort_values('due_date')
        rows=[]
        for _,r in over.iterrows():
            t=tenant_map.get(r.get('tenant_id'),{})
            rows.append({"اسم المستأجر":t.get('commercial_name') or t.get('name',''),"تاريخ الاستحقاق":str(r['due_date'].date()),"المبلغ المستحق السداد":f"{r['remaining']:,.0f}","المدة بالايام من تاريخ الاستحقاق":f"{(today-r['due_date'].date()).days} يوم","نوع الإيجار":t.get('rent_type','شهري')})
        if rows: st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        else: st.info("لا توجد متأخرات")
        if rows: st.write(f"**إجمالي المتأخر:** {over['remaining'].sum():,.0f} ريال")
    st.markdown("<div class='header-orange'>4️⃣ تقرير تواريخ العقد - مرتب حسب التاريخ</div>", unsafe_allow_html=True)
    if not df_t.empty and 'end_date' in df_t:
        df_t2=df_t.copy(); df_t2['end_date_dt']=pd.to_datetime(df_t2['end_date'], errors='coerce'); df_t2=df_t2.dropna(subset=['end_date_dt']).sort_values('end_date_dt')
        rows=[]
        for _,t in df_t2.iterrows():
            if t.get('archived'): continue
            rows.append({"اسم المستأجر":t.get('commercial_name') or t.get('name',''),"تاريخ انتهاء العقد":str(t['end_date_dt'].date()),"قيمة الإيجار شامل ضريبة القيمة المضافة":f"{float(t.get('total',0)):,.0f}","ملاحظات على المستأجر":f"{t.get('status_note','')} - {t.get('tenant_notes','')}"})
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

elif menu=="⚙️ الإعدادات":
    st.subheader("⚙️ الإعدادات")
    st.success("✅ متصل بـ Supabase - الحفظ تلقائي")
    st.write(f"**عدد المستأجرين المحفوظين حالياً في قاعدة البيانات:** {len(tenants)}")
    st.write(f"**عدد الأقساط:** {len(installments)} | **عدد السندات:** {len(receipts)}")
    st.write("**أنواع الإيجار:** شهري | ربع سنوي | نصف سنوي | سنوي")
    st.write("**حالة المستأجر:** مستمر | انتهاء العقد | عدم الرغبة بالتجديد | قضية | استبعاد المستأجر | ممتنع عن السداد | أخرى")
    if st.button("🔄 تحديث"): st.rerun()
