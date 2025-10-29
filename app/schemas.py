from typing import Optional, Dict
from pydantic import BaseModel
from datetime import date


class TransactionIn(BaseModel):
    user_id: int
    date: Optional[date]
    amount: float
    description: str
    merchant: Optional[str] = None
    raw_type: Optional[str] = None


class TransactionOut(BaseModel):
    id: int
    user_id: int
    date: date
    amount: float
    description: str
    merchant: Optional[str] = None
    raw_type: Optional[str] = None
    category: Optional[str] = None

# Pydantic v2: allow loading from ORM objects via attributes
    model_config = {"from_attributes": True}


class BudgetSuggestion(BaseModel):
    user_id: int
    monthly_income: float
    budgets: Dict[str, float]
    savings_target_pct: float
    rationale: Dict[str, str]
