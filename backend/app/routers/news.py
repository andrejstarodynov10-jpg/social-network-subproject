from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import CurrentAdmin, CurrentUser
from app.models import Comment, News
from app.schemas import CommentCreate, CommentOut, NewsOut
from app.services import (
    create_comment,
    delete_image_file,
    get_news_out,
    list_comments,
    news_select,
    save_image,
    to_news_out,
)

router = APIRouter(prefix="/api/news", tags=["news"])

Title = Annotated[str, Form(min_length=1, max_length=150)]
Body = Annotated[str, Form(min_length=1, max_length=20000)]
Category = Annotated[str, Form(min_length=1, max_length=50)]


def clean(value: str) -> str:
    """Убирает пробелы по краям; пустое значение — ошибка 422."""
    value = value.strip()
    if not value:
        raise HTTPException(status_code=422, detail="Поля не должны быть пустыми")
    return value


def get_news_or_404(db: Session, news_id: int) -> News:
    news = db.get(News, news_id)
    if news is None:
        raise HTTPException(status_code=404, detail="Новость не найдена")
    return news


def has_file(image: UploadFile | None) -> bool:
    return image is not None and bool(image.filename)


@router.get("", response_model=list[NewsOut])
def list_news(
    user: CurrentUser,
    db: Session = Depends(get_db),
    category: str | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    query = news_select()
    if category:
        query = query.where(News.category == category)
    rows = db.execute(query.order_by(News.created_at.desc(), News.id.desc()).limit(limit).offset(offset)).all()
    return [to_news_out(row) for row in rows]


# Этот адрес должен стоять выше /{news_id}, иначе «categories» примут за номер новости
@router.get("/categories", response_model=list[str])
def list_categories(user: CurrentUser, db: Session = Depends(get_db)):
    return list(db.scalars(select(News.category).distinct().order_by(News.category)).all())


@router.get("/{news_id}", response_model=NewsOut)
def get_news(news_id: int, user: CurrentUser, db: Session = Depends(get_db)):
    news = get_news_out(db, news_id)
    if news is None:
        raise HTTPException(status_code=404, detail="Новость не найдена")
    return news


@router.post("", response_model=NewsOut, status_code=201)
def create_news(
    admin: CurrentAdmin,
    title: Title,
    text: Body,
    category: Category,
    image: UploadFile | None = File(default=None),
    db: Session = Depends(get_db),
):
    title, text, category = clean(title), clean(text), clean(category)
    image_path = save_image(image) if has_file(image) else None

    news = News(title=title, text=text, category=category, image_path=image_path, author_id=admin.id)
    db.add(news)
    db.commit()
    return get_news_out(db, news.id)


@router.put("/{news_id}", response_model=NewsOut)
def update_news(
    news_id: int,
    admin: CurrentAdmin,
    title: Title,
    text: Body,
    category: Category,
    image: UploadFile | None = File(default=None),
    remove_image: bool = Form(default=False),
    db: Session = Depends(get_db),
):
    news = get_news_or_404(db, news_id)
    title, text, category = clean(title), clean(text), clean(category)

    old_image = news.image_path
    if has_file(image):
        news.image_path = save_image(image)  # новая картинка заменяет старую
    elif remove_image:
        news.image_path = None

    news.title, news.text, news.category = title, text, category
    db.commit()

    if news.image_path != old_image:
        delete_image_file(old_image)
    return get_news_out(db, news_id)


@router.delete("/{news_id}", status_code=204)
def delete_news(news_id: int, admin: CurrentAdmin, db: Session = Depends(get_db)):
    news = get_news_or_404(db, news_id)
    image_path = news.image_path
    db.delete(news)  # комментарии удаляет база (ON DELETE CASCADE)
    db.commit()
    delete_image_file(image_path)


@router.get("/{news_id}/comments", response_model=list[CommentOut])
def list_news_comments(news_id: int, user: CurrentUser, db: Session = Depends(get_db)):
    get_news_or_404(db, news_id)
    return list_comments(db, Comment.news_id == news_id)


@router.post("/{news_id}/comments", response_model=CommentOut, status_code=201)
def add_news_comment(news_id: int, data: CommentCreate, user: CurrentUser, db: Session = Depends(get_db)):
    get_news_or_404(db, news_id)
    return create_comment(db, user.id, data.text, news_id=news_id)
