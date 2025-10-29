# AI Budgeting Assistant - MVP

Minimal FastAPI app that provides a personal budgeting assistant API with CSV ingest, simple ML-based categorization, budget forecasting, and alerting using SQLite and scikit-learn.

Run (after installing dependencies):

```powershell
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# To use the Streamlit UI (recommended for demo):
streamlit run streamlit_app.py
```

Endpoints:
- POST /upload_csv : upload CSV of transactions
- POST /transactions : add a single transaction (TransactionIn)
- GET /transactions : list transactions (optional user_id)
- POST /train_categorizer : retrain synthetic ML model
- POST /categorize : categorize a transaction payload without saving
- GET /budget_suggestion : get budget suggestion (query params user_id, monthly_income)
- GET /alerts : get proactive alerts (query params user_id, monthly_income)

Notes:
- This is an MVP prototype. For production add auth, encryption, persistent model storage, and better datasets.
