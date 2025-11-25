import pytest
from app.services.typing import CategoryIn, TransactionIn, BudgetIn
from datetime import date

def test_category_type_validation():
    with pytest.raises(ValueError):
        CategoryIn(name="X", type="other")
    ok = CategoryIn(name="Їжа", type="expense")
    assert ok.type == "expense"

def test_transaction_amount_nonzero():
    with pytest.raises(ValueError):
        TransactionIn(date=date.today(), amount=0, category_id=1)

def test_budget_model():
    b = BudgetIn(category_id=1, month="2025-11", limit_amount=1000.0)
    assert b.month.startswith("2025-")
