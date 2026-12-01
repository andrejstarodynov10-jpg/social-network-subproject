from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

# Строка без пробелов по краям: пустой текст (только пробелы) не пройдёт проверку min_length
Text1000 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)]
Text2000 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class ORMModel(BaseModel):
    """Базовый класс: модель можно создавать из объекта SQLAlchemy."""

    model_config = ConfigDict(from_attributes=True)


# ---------- Пользователи ----------
class UserRegister(BaseModel):
    username: str = Field(min_length=3, max_length=30, pattern=r"^[A-Za-z0-9_]+$")
    password: str = Field(min_length=8, max_length=128)
    display_name: str | None = Field(default=None, max_length=50)


class UserLogin(BaseModel):
    username: str = Field(max_length=100)
    password: str = Field(max_length=128)


class UserOut(ORMModel):
    id: int
    username: str
    display_name: str
    bio: str
    role: str
    created_at: datetime


class UserUpdate(BaseModel):
    """Изменение профиля. Поля, которых нет в запросе (или null), не меняются."""

    display_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)] | None = None
    bio: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] | None = None


class AuthorOut(ORMModel):
    id: int
    username: str
    display_name: str


# ---------- Посты и комментарии ----------
class PostCreate(BaseModel):
    text: Text2000


class PostOut(BaseModel):
    id: int
    text: str
    created_at: datetime
    author: AuthorOut
    likes_count: int
    liked_by_me: bool
    comments_count: int


class CommentCreate(BaseModel):
    text: Text1000


class CommentOut(ORMModel):
    id: int
    text: str
    created_at: datetime
    author: AuthorOut


# ---------- Новости ----------
class NewsOut(BaseModel):
    id: int
    title: str
    text: str
    category: str
    image_url: str | None
    created_at: datetime
    updated_at: datetime
    author: AuthorOut
    comments_count: int


# ---------- Оповещения ----------
class AnnouncementCreate(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    text: Text2000


class AnnouncementOut(ORMModel):
    id: int
    title: str
    text: str
    created_at: datetime
    author: AuthorOut
