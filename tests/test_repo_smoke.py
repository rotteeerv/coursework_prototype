from app.models.db import init_db
from app.services import repo
from datetime import date

def setup_module(module):
    init_db()

def test_crud_smoke():
    c = repo.create_category(repo.CategoryIn(name="Зарплата", type="income"))
    e = repo.create_category(repo.CategoryIn(name="Їжа", type="expense"))
    assert c.id != e.id
    repo.create_transaction(repo.TransactionIn(date=date.today(), amount=1000.0, description="тест", category_id=c.id))
    txs = repo.list_transactions()
    assert len(txs) >= 1
