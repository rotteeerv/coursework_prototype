from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

engine = create_engine("sqlite:///finance.db", echo=False, future=True)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    future=True,
    expire_on_commit=False,  # атрибути не «протухають» після commit
)

Base = declarative_base()

def init_db():
    """Створюємо таблиці та додаємо базові категорії при першому запуску."""
    from .entities import Category, Transaction, Budget  # noqa
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as s:
        if s.query(Category).count() == 0:
            s.add_all([
                Category(name="Зарплата", type="income"),
                Category(name="Подарунок", type="income"),
                Category(name="Їжа", type="expense"),
                Category(name="Транспорт", type="expense"),
                Category(name="Оренда", type="expense"),
                Category(name="Здоров'я", type="expense"),
                Category(name="Комунальні", type="expense"),
                Category(name="Розваги", type="expense"),
            ])
            s.commit()
