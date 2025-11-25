from sqlalchemy import Integer, String, Float, ForeignKey, Date
from sqlalchemy.orm import relationship, Mapped, mapped_column
from .db import Base

class Category(Base):
    __tablename__ = "categories"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    type: Mapped[str] = mapped_column(String(10), nullable=False)  # "income" | "expense"
    transactions = relationship("Transaction", back_populates="category")
    def __repr__(self): return f"<Category {self.name} ({self.type})>"

class Transaction(Base):
    __tablename__ = "transactions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    date: Mapped[Date] = mapped_column(Date, nullable=False)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    description: Mapped[str] = mapped_column(String(255), default="")
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"), nullable=False)
    category = relationship("Category", back_populates="transactions")
    def __repr__(self): return f"<Transaction {self.date} {self.amount} {self.category_id}>"

class Budget(Base):
    __tablename__ = "budgets"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"), nullable=False)
    month: Mapped[str] = mapped_column(String(7), nullable=False)  # YYYY-MM
    limit_amount: Mapped[float] = mapped_column(Float, nullable=False)
    category = relationship("Category")
    def __repr__(self): return f"<Budget {self.month} {self.category_id} {self.limit_amount}>"
