from fastapi import FastAPI, Depends, UploadFile, File, HTTPException, Query
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import uvicorn
import pandas as pd
from datetime import datetime, date
from typing import List, Optional

from app.database import get_db, engine, SessionLocal
from app import models, schemas, ml_model, budget as budget_module, alerts as alerts_module
from app.seed import init_db, ensure_demo_user, seed_transactions

from sqlalchemy.orm import Session


@asynccontextmanager
async def lifespan(app: FastAPI):
    # initialize DB and seed before the app starts
    init_db()
    db = SessionLocal()
    try:
        user = ensure_demo_user(db)
        seed_transactions(db, user)
    finally:
        db.close()

    # train ML model at startup (synthetic)
    try:
        ml_model.train_model()
    except Exception:
        pass

    yield


app = FastAPI(title="AI Budgeting Assistant - MVP", lifespan=lifespan)

# serve static frontend
app.mount("/static", StaticFiles(directory="static"), name="static")



@app.get("/", include_in_schema=False)
def root():
    # return the single-page app
    return FileResponse("static/index.html")


@app.post("/upload_csv")
def upload_csv(file: UploadFile = File(...)):
    try:
        df = pd.read_csv(file.file)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"CSV parse error: {e}")

    created = 0
    db = SessionLocal()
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

            t = models.Transaction(user_id=user_id, date=dt, amount=amount, description=desc, merchant=merchant, raw_type=raw_type, category=cat)
            db.add(t)
            created += 1

        db.commit()
    finally:
        db.close()

    return {"status": "ok", "created": created}


@app.post("/transactions", response_model=schemas.TransactionOut)
def create_transaction(payload: schemas.TransactionIn):
    db = SessionLocal()
    try:
        dt = payload.date or date.today()
        text = " ".join(filter(None, [payload.description, payload.merchant or "", payload.raw_type or ""]))
        cat = ml_model.categorize_text(text)
        t = models.Transaction(user_id=payload.user_id, date=dt, amount=payload.amount, description=payload.description, merchant=payload.merchant, raw_type=payload.raw_type, category=cat)
        db.add(t)
        db.commit()
        db.refresh(t)
        return t
    finally:
        db.close()


@app.get("/transactions", response_model=List[schemas.TransactionOut])
def list_transactions(user_id: Optional[int] = Query(None)):
    db = SessionLocal()
    try:
        q = db.query(models.Transaction)
        if user_id:
            q = q.filter(models.Transaction.user_id == user_id)
        txs = q.order_by(models.Transaction.date.desc()).all()
        return txs
    finally:
        db.close()


@app.post("/train_categorizer")
def train_categorizer():
    res = ml_model.train_model()
    return res


@app.post("/categorize")
def categorize(payload: schemas.TransactionIn):
    text = " ".join(filter(None, [payload.description, payload.merchant or "", payload.raw_type or ""]))
    cat = ml_model.categorize_text(text)
    return {"category": cat}


@app.get("/budget_suggestion", response_model=schemas.BudgetSuggestion)
def budget_suggestion(user_id: int = Query(...), monthly_income: float = Query(...)):
    db = SessionLocal()
    try:
        txs = db.query(models.Transaction).filter(models.Transaction.user_id == user_id).all()
        suggestion = budget_module.suggest_budgets(user_id, monthly_income, txs)
        return suggestion
    finally:
        db.close()


@app.get("/alerts")
def get_alerts(user_id: int = Query(...), monthly_income: float = Query(...)):
    db = SessionLocal()
    try:
        txs = db.query(models.Transaction).filter(models.Transaction.user_id == user_id).all()
        suggestion = budget_module.suggest_budgets(user_id, monthly_income, txs)
        alerts = alerts_module.generate_alerts(txs, suggestion["budgets"])
        return {"alerts": alerts}
    finally:
        db.close()


if __name__ == "__main__":
    # allow running with `python main.py` for convenience in dev
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
