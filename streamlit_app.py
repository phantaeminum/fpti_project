import streamlit as st
import pandas as pd
from datetime import date
from io import StringIO

from app.database import SessionLocal
from app import models, ml_model, budget as budget_module, alerts as alerts_module

st.set_page_config(page_title="AI Budgeting Assistant", layout="wide")

CSS = """
<style>
/* subtle card look */
.stCard { padding: 18px; border-radius: 12px; box-shadow: 0 2px 12px rgba(0,0,0,0.06); }
.big { font-size:18px }
</style>
"""

st.markdown(CSS, unsafe_allow_html=True)

def get_db():
    return SessionLocal()


def insert_transaction(db, user_id, dt, amount, description, merchant, raw_type, category):
    t = models.Transaction(user_id=user_id, date=dt, amount=amount, description=description, merchant=merchant, raw_type=raw_type, category=category)
    db.add(t)
    db.commit()


def load_transactions(user_id=None):
    db = get_db()
    try:
        q = db.query(models.Transaction)
        if user_id:
            q = q.filter(models.Transaction.user_id == user_id)
        txs = q.order_by(models.Transaction.date.desc()).all()
        rows = []
        for t in txs:
            rows.append({
                "id": t.id,
                "user_id": t.user_id,
                "date": t.date,
                "amount": t.amount,
                "description": t.description,
                "merchant": t.merchant,
                "category": t.category,
            })
        return pd.DataFrame(rows)
    finally:
        db.close()


st.title("✨ AI Budgeting Assistant — MVP")

with st.sidebar:
    st.header("Actions")
    page = st.radio("Go to", ["Dashboard","Upload CSV","Add Transaction","Categorize","Budget","Alerts"], index=0)
    st.markdown("---")
    st.caption("Local demo UI — uses the project DB & ML modules directly.")


if page == "Dashboard":
    st.subheader("Recent transactions")
    df = load_transactions()
    st.dataframe(df)

elif page == "Upload CSV":
    st.subheader("Upload transactions CSV")
    uploaded = st.file_uploader("Choose a CSV file", type=["csv"])
    if uploaded:
        content = uploaded.read().decode("utf-8")
        df = pd.read_csv(StringIO(content))
        st.write("Preview:")
        st.dataframe(df.head())
        if st.button("Ingest CSV"):
            db = get_db()
            created = 0
            with st.spinner("Ingesting..."):
                try:
                    for _, row in df.iterrows():
                        user_id = int(row.get("user_id", 1))
                        raw_date = row.get("date")
                        if pd.isna(raw_date):
                            dt = date.today()
                        else:
                            dt = pd.to_datetime(raw_date).date()
                        amount = float(row.get("amount", 0.0))
                        desc = str(row.get("description", ""))
                        merchant = row.get("merchant") if not pd.isna(row.get("merchant")) else None
                        raw_type = row.get("raw_type") if not pd.isna(row.get("raw_type")) else None
                        text = " ".join(filter(None, [desc, str(merchant) if merchant else "", str(raw_type) if raw_type else ""]))
                        cat = ml_model.categorize_text(text)
                        insert_transaction(db, user_id, dt, amount, desc, merchant, raw_type, cat)
                        created += 1
                finally:
                    db.close()
            st.success(f"Inserted {created} transactions")

elif page == "Add Transaction":
    st.subheader("Add a single transaction")
    with st.form("tx_form"):
        user_id = st.number_input("User ID", value=1, min_value=1)
        dt = st.date_input("Date", value=date.today())
        amount = st.number_input("Amount (positive inflow, negative outflow)", value=0.0, format="%f")
        description = st.text_input("Description")
        merchant = st.text_input("Merchant (optional)")
        raw_type = st.text_input("Raw type (optional)")
        submitted = st.form_submit_button("Add")
        if submitted:
            text = " ".join(filter(None, [description, merchant or "", raw_type or ""]))
            cat = ml_model.categorize_text(text)
            db = get_db()
            try:
                insert_transaction(db, user_id, dt, amount, description, merchant or None, raw_type or None, cat)
                st.success("Transaction added")
            finally:
                db.close()

elif page == "Categorize":
    st.subheader("Quick categorize (rules + ML)")
    text = st.text_area("Description / merchant / raw_type")
    if st.button("Categorize"):
        with st.spinner("Classifying..."):
            cat = ml_model.categorize_text(text)
            st.success(f"Predicted category: {cat}")

elif page == "Budget":
    st.subheader("Get budget suggestion")
    user_id = st.number_input("User ID", value=1, min_value=1)
    income = st.number_input("Monthly income", value=50000.0, format="%f")
    if st.button("Suggest budget"):
        db = get_db()
        try:
            txs = db.query(models.Transaction).filter(models.Transaction.user_id == user_id).all()
            suggestion = budget_module.suggest_budgets(user_id, income, txs)
            st.json(suggestion)
        finally:
            db.close()

elif page == "Alerts":
    st.subheader("Spending alerts")
    user_id = st.number_input("User ID", value=1, min_value=1, key="alerts_user")
    income = st.number_input("Monthly income", value=50000.0, format="%f", key="alerts_income")
    if st.button("Check alerts"):
        db = get_db()
        try:
            txs = db.query(models.Transaction).filter(models.Transaction.user_id == user_id).all()
            suggestion = budget_module.suggest_budgets(user_id, income, txs)
            alerts = alerts_module.generate_alerts(txs, suggestion["budgets"])
            st.json({"alerts": alerts})
        finally:
            db.close()

st.markdown("---")
st.caption("MVP — For production: add auth, validation, secure storage, and a proper trained ML dataset.")
