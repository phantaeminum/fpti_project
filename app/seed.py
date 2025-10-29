from datetime import date, timedelta
import random

from .database import SessionLocal, engine
from .models import Base, User, Transaction


def init_db():
    Base.metadata.create_all(bind=engine)


def ensure_demo_user(db):
    user = db.query(User).filter(User.name == "Demo User").first()
    if not user:
        user = User(name="Demo User", monthly_income=50000.0)
        db.add(user)
        db.commit()
        db.refresh(user)
    return user


def seed_transactions(db, user, months=6):
    # if there are already transactions, skip
    count = db.query(Transaction).filter(Transaction.user_id == user.id).count()
    if count > 0:
        return

    categories = ["groceries", "transport", "dining", "rent", "utilities", "entertainment", "shopping", "health"]
    merchants = ["Supermarket", "Uber", "Cafe", "Landlord", "Electricity Board", "Netflix", "Myntra", "Clinic"]

    today = date.today()
    for m in range(months * 4):
        # pick random date in last `months` months
        days_ago = random.randint(0, months * 30)
        d = today - timedelta(days=days_ago)
        cat = random.choice(categories)
        merchant = random.choice(merchants)
        amount = round(random.uniform(50, 5000), 2)
        if cat == "rent":
            amount = round(random.uniform(10000, 20000), 2)
        # negative for outflow except salary
        if cat != "salary":
            amount = -abs(amount)

        t = Transaction(user_id=user.id, date=d, amount=amount, description=f"{cat} payment", merchant=merchant, raw_type=cat, category=cat)
        db.add(t)

    db.commit()
