from contextlib import contextmanager
from datetime import date, datetime
from typing import Iterable, Tuple
from pathlib import Path
import csv

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.models.db import SessionLocal
from app.models.entities import Transaction, Category, Budget
from .typing import TransactionIn, CategoryIn, BudgetIn

@contextmanager
def session_scope():
    s: Session = SessionLocal()
    try:
        yield s
        s.commit()
    except Exception:
        s.rollback()
        raise
    finally:
        s.close()

# ---------- Категорії ----------
def create_category(data: CategoryIn) -> Category:
    with session_scope() as s:
        c = Category(name=data.name, type=data.type)
        s.add(c); s.flush(); s.refresh(c)
        return c

def list_categories() -> list[Category]:
    with session_scope() as s:
        return s.query(Category).order_by(Category.type.desc(), Category.name.asc()).all()

def update_category(cat_id: int, name: str, type_: str) -> None:
    with session_scope() as s:
        c = s.get(Category, cat_id)
        if not c: return
        c.name, c.type = name, type_

def delete_category(cat_id: int) -> None:
    with session_scope() as s:
        c = s.get(Category, cat_id)
        if c: s.delete(c)

# ---------- Транзакції ----------
def create_transaction(data: TransactionIn) -> Transaction:
    with session_scope() as s:
        t = Transaction(
            date=data.date, amount=data.amount,
            description=data.description or "", category_id=data.category_id
        )
        s.add(t); s.flush(); s.refresh(t)
        return t

def list_transactions(from_date: date | None = None, to_date: date | None = None, q: str | None = None) -> list[Transaction]:
    with session_scope() as s:
        qry = s.query(Transaction).options(joinedload(Transaction.category)).order_by(
            Transaction.date.desc(), Transaction.id.desc()
        )
        if from_date: qry = qry.filter(Transaction.date >= from_date)
        if to_date:   qry = qry.filter(Transaction.date <= to_date)
        if q:
            like = f"%{q.lower()}%"
            qry = qry.filter(func.lower(Transaction.description).like(like))
        return qry.all()

def update_transaction(tx_id: int, *, date_: date, amount: float, description: str, category_id: int) -> None:
    with session_scope() as s:
        t = s.get(Transaction, tx_id)
        if not t: return
        t.date, t.amount, t.description, t.category_id = date_, amount, description, category_id

def delete_transaction(tx_id: int) -> None:
    with session_scope() as s:
        t = s.get(Transaction, tx_id)
        if t: s.delete(t)

# ---------- Імпорт/Експорт CSV ----------
CSV_HEADER = ["date", "amount", "description", "category_name"]

def export_transactions_csv(path: str, month: str | None = None) -> int:
    rows = []
    if month:
        start, end_ex = _month_bounds(month)
        txs = list_transactions(from_date=start, to_date=end_ex)
    else:
        txs = list_transactions()
    for t in txs:
        rows.append([t.date.isoformat(), f"{t.amount:.2f}", t.description or "", (t.category.name if t.category else "")])
    p = Path(path); p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(CSV_HEADER); w.writerows(rows)
    return len(rows)

def import_transactions_csv(path: str) -> int:
    p = Path(path)
    if not p.exists(): return 0
    count = 0
    with p.open("r", newline="", encoding="utf-8") as f, session_scope() as s:
        r = csv.DictReader(f)
        first_cat = s.query(Category).first()
        for row in r:
            cat_name = (row.get("category_name") or "").strip()
            cat = s.query(Category).filter(Category.name == cat_name).first() if cat_name else None
            if not cat and cat_name:
                cat = Category(name=cat_name, type="expense"); s.add(cat); s.flush()
            t = Transaction(
                date=datetime.fromisoformat(row["date"]).date(),
                amount=float(row["amount"]),
                description=row.get("description") or "",
                category_id=(cat.id if cat else (first_cat.id if first_cat else None))
            )
            if t.category_id is None:
                continue
            s.add(t); count += 1
    return count

# ---------- Агрегації по місяцю ----------
def _month_bounds(month: str) -> tuple[date, date]:
    start = datetime.strptime(month, "%Y-%m").date().replace(day=1)
    if start.month == 12:
        next_m = start.replace(year=start.year + 1, month=1, day=1)
    else:
        next_m = start.replace(month=start.month + 1, day=1)
    return start, next_m  # [start, next_m)

def totals_for_month(month: str) -> dict:
    start, end_ex = _month_bounds(month)
    with session_scope() as s:
        inc = (s.query(func.coalesce(func.sum(Transaction.amount), 0.0))
                 .join(Category, Category.id == Transaction.category_id)
                 .filter(Transaction.date >= start, Transaction.date < end_ex, Category.type == "income")
                 .scalar()) or 0.0
        exp = (s.query(func.coalesce(func.sum(Transaction.amount), 0.0))
                 .join(Category, Category.id == Transaction.category_id)
                 .filter(Transaction.date >= start, Transaction.date < end_ex, Category.type == "expense")
                 .scalar()) or 0.0
        exp_abs = abs(exp)
        return {"income": float(inc), "expense": float(exp_abs), "net": float(inc - exp_abs)}

def expenses_by_category(month: str) -> Iterable[Tuple[str, float]]:
    start, end_ex = _month_bounds(month)
    with session_scope() as s:
        rows = (s.query(Category.name, func.coalesce(func.sum(Transaction.amount), 0.0))
                  .join(Transaction, Transaction.category_id == Category.id)
                  .filter(Transaction.date >= start, Transaction.date < end_ex, Category.type == "expense")
                  .group_by(Category.id).order_by(Category.name).all())
        return [(name, float(abs(total))) for name, total in rows]

# ---------- Бюджети ----------
def upsert_budget(data: BudgetIn) -> Budget:
    with session_scope() as s:
        b = s.query(Budget).filter(Budget.category_id==data.category_id, Budget.month==data.month).first()
        if b: b.limit_amount = data.limit_amount
        else:
            b = Budget(category_id=data.category_id, month=data.month, limit_amount=data.limit_amount)
            s.add(b)
        s.flush(); s.refresh(b); return b

def list_budgets(month: str | None = None) -> list[Budget]:
    with session_scope() as s:
        q = s.query(Budget).options(joinedload(Budget.category)).order_by(Budget.month.desc(), Budget.id.desc())
        if month: q = q.filter(Budget.month == month)
        return q.all()

def update_budget(budget_id: int, *, category_id: int, month: str, limit_amount: float) -> None:
    with session_scope() as s:
        b = s.get(Budget, budget_id)
        if not b: return
        b.category_id, b.month, b.limit_amount = category_id, month, limit_amount

def delete_budget(budget_id: int) -> None:
    with session_scope() as s:
        b = s.get(Budget, budget_id)
        if b: s.delete(b)

def expense_used_for_category_month(category_id: int, month: str) -> float:
    start, end_ex = _month_bounds(month)
    with session_scope() as s:
        total = (s.query(func.coalesce(func.sum(Transaction.amount), 0.0))
                   .filter(Transaction.category_id==category_id, Transaction.date>=start, Transaction.date<end_ex)
                   .scalar()) or 0.0
        return float(abs(total))
