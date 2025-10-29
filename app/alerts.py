from datetime import date
from typing import List, Dict


def generate_alerts(transactions: List[object], budgets: Dict[str, float]) -> List[Dict]:
    # Sum current month's category-wise spend
    from collections import defaultdict

    now = date.today()
    sums = defaultdict(float)
    for t in transactions:
        if t.date.year == now.year and t.date.month == now.month:
            cat = t.category or "uncategorized"
            sums[cat] += abs(t.amount)

    alerts = []
    for cat, budget in budgets.items():
        spent = sums.get(cat, 0.0)
        # project full month by current day pace
        day = now.day or 1
        projected = spent / day * 30
        if projected > budget:
            alerts.append({"category": cat, "projected": projected, "budget": budget, "message": "Over-budget"})
        elif projected > 0.95 * budget:
            alerts.append({"category": cat, "projected": projected, "budget": budget, "message": "Approaching budget"})

    return alerts
