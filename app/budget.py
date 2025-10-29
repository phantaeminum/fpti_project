from collections import defaultdict
from datetime import date
from typing import Dict, List

from sqlalchemy import func

from .models import Transaction


def compute_category_medians(transactions: List[Transaction], months: int = 6) -> Dict[str, float]:
    sums = defaultdict(list)
    for t in transactions:
        cat = t.category or "uncategorized"
        sums[cat].append(abs(t.amount))

    medians = {}
    for cat, vals in sums.items():
        vals.sort()
        n = len(vals)
        med = vals[n // 2] if n % 2 == 1 else (vals[n // 2 - 1] + vals[n // 2]) / 2.0
        medians[cat] = med
    return medians


def suggest_budgets(user_id: int, monthly_income: float, transactions: List[Transaction]) -> dict:
    medians = compute_category_medians(transactions)

    # income volatility: use simple std/mean of monthly totals
    # We'll compute monthly totals from transactions' dates
    monthly_totals = defaultdict(float)
    for t in transactions:
        key = (t.date.year, t.date.month)
        monthly_totals[key] += t.amount

    totals = [v for v in monthly_totals.values() if v != 0]
    volatility = 0.0
    if len(totals) >= 2:
        import statistics

        mean = statistics.mean(totals)
        stdev = statistics.pstdev(totals)
        volatility = abs(stdev) / (abs(mean) if mean != 0 else 1)

    savings_target = 0.15
    if volatility > 0.15:
        savings_target = 0.1

    essentials = {k: v for k, v in medians.items() if k in ("rent", "utilities", "taxes")}
    discretionary = {k: v for k, v in medians.items() if k not in essentials}

    budgets = {}
    # allocate essentials as median
    for k, v in essentials.items():
        budgets[k] = v

    # remaining income after savings and essentials
    savings_amt = monthly_income * savings_target
    remaining = max(0.0, monthly_income - savings_amt - sum(budgets.values()))

    # distribute remaining proportionally to historical discretionary medians
    total_discr = sum(discretionary.values()) or 1.0
    for k, v in discretionary.items():
        budgets[k] = round(remaining * (v / total_discr), 2)

    rationale = {
        "savings_target_pct": f"Set to {savings_target*100:.0f}% based on income volatility {volatility:.2f}",
        "essentials": "Based on median historical spend",
        "discretionary": "Distributed proportionally to historical spend",
    }

    return {
        "user_id": user_id,
        "monthly_income": monthly_income,
        "budgets": budgets,
        "savings_target_pct": savings_target,
        "rationale": rationale,
    }
