from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings

# engine — подключение к базе данных
engine = create_engine(settings.database_url)

# SessionLocal — фабрика сессий. Одна сессия = один запрос к API.
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    """Базовый класс для всех моделей (таблиц)."""


def get_db():
    """Выдаёт обработчику сессию и обязательно закрывает её после ответа.
    Используется так: db: Session = Depends(get_db)"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
