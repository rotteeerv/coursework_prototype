from pydantic import BaseModel, Field, field_validator
from datetime import date

class CategoryIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    type: str
    @field_validator("type")
    def _vt(cls, v):
        if v not in ("income", "expense"):
            raise ValueError("type має бути 'income' або 'expense'")
        return v

class TransactionIn(BaseModel):
    date: date
    amount: float
    category_id: int
    description: str | None = ""
    @field_validator("amount")
    def _nz(cls, v):
        if v == 0:
            raise ValueError("сума не може дорівнювати нулю")
        return v

class BudgetIn(BaseModel):
    category_id: int
    month: str  # YYYY-MM
    limit_amount: float
