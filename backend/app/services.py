"""Вспомогательные функции: сборка ответов с подсчётом лайков и комментариев, работа с картинками."""
from uuid import uuid4

from fastapi import HTTPException, UploadFile
from sqlalchemy import exists, func, select
from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.models import Comment, News, Post, PostLike
from app.schemas import AuthorOut, CommentOut, NewsOut, PostOut


# ---------- Посты ----------
def post_select(current_user_id: int):
    """Запрос постов сразу с числом лайков, числом комментариев и признаком «лайкнул я»."""
    likes_count = (
        select(func.count(PostLike.user_id)).where(PostLike.post_id == Post.id).correlate(Post).scalar_subquery()
    )
    comments_count = (
        select(func.count(Comment.id)).where(Comment.post_id == Post.id).correlate(Post).scalar_subquery()
    )
    liked_by_me = exists().where(PostLike.post_id == Post.id, PostLike.user_id == current_user_id).correlate(Post)
    return select(Post, likes_count, comments_count, liked_by_me).options(joinedload(Post.author))


def to_post_out(row) -> PostOut:
    post, likes_count, comments_count, liked_by_me = row
    return PostOut(
        id=post.id,
        text=post.text,
        created_at=post.created_at,
        author=AuthorOut.model_validate(post.author),
        likes_count=likes_count,
        liked_by_me=bool(liked_by_me),
        comments_count=comments_count,
    )


def get_post_out(db: Session, post_id: int, current_user_id: int) -> PostOut | None:
    row = db.execute(post_select(current_user_id).where(Post.id == post_id)).first()
    return to_post_out(row) if row else None


# ---------- Комментарии ----------
def list_comments(db: Session, condition) -> list[CommentOut]:
    """Комментарии по условию (к посту или к новости), старые сверху."""
    comments = db.scalars(
        select(Comment)
        .options(joinedload(Comment.author))
        .where(condition)
        .order_by(Comment.created_at, Comment.id)
    ).all()
    return [CommentOut.model_validate(comment) for comment in comments]


def create_comment(db: Session, author_id: int, text: str, post_id: int | None = None, news_id: int | None = None) -> CommentOut:
    comment = Comment(text=text, author_id=author_id, post_id=post_id, news_id=news_id)
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return CommentOut.model_validate(comment)


# ---------- Новости ----------
def news_select():
    comments_count = (
        select(func.count(Comment.id)).where(Comment.news_id == News.id).correlate(News).scalar_subquery()
    )
    return select(News, comments_count).options(joinedload(News.author))


def to_news_out(row) -> NewsOut:
    news, comments_count = row
    return NewsOut(
        id=news.id,
        title=news.title,
        text=news.text,
        category=news.category,
        image_url=f"/uploads/{news.image_path}" if news.image_path else None,
        created_at=news.created_at,
        updated_at=news.updated_at,
        author=AuthorOut.model_validate(news.author),
        comments_count=comments_count,
    )


def get_news_out(db: Session, news_id: int) -> NewsOut | None:
    row = db.execute(news_select().where(News.id == news_id)).first()
    return to_news_out(row) if row else None


# ---------- Картинки ----------
def detect_image_ext(data: bytes) -> str | None:
    """Определяет тип картинки по первым байтам файла (а не по имени, которое можно подделать)."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return ".gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return None


def save_image(upload: UploadFile) -> str:
    """Проверяет и сохраняет картинку в папку uploads. Возвращает имя файла."""
    data = upload.file.read(settings.max_image_size + 1)
    if len(data) > settings.max_image_size:
        raise HTTPException(status_code=413, detail="Картинка больше 5 МБ")
    ext = detect_image_ext(data)
    if ext is None:
        raise HTTPException(status_code=415, detail="Допустимы только PNG, JPEG, GIF и WEBP")

    settings.uploads_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid4().hex}{ext}"
    (settings.uploads_dir / filename).write_bytes(data)
    return filename


def delete_image_file(filename: str | None) -> None:
    if filename:
        (settings.uploads_dir / filename).unlink(missing_ok=True)
