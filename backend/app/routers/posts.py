from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import CurrentUser
from app.models import Comment, Post, PostLike
from app.schemas import CommentCreate, CommentOut, PostCreate, PostOut
from app.services import create_comment, get_post_out, list_comments, post_select, to_post_out

router = APIRouter(prefix="/api/posts", tags=["posts"])


def get_post_or_404(db: Session, post_id: int) -> Post:
    post = db.get(Post, post_id)
    if post is None:
        raise HTTPException(status_code=404, detail="Пост не найден")
    return post


@router.get("", response_model=list[PostOut])
def list_posts(
    user: CurrentUser,
    db: Session = Depends(get_db),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    rows = db.execute(
        post_select(user.id).order_by(Post.created_at.desc(), Post.id.desc()).limit(limit).offset(offset)
    ).all()
    return [to_post_out(row) for row in rows]


@router.post("", response_model=PostOut, status_code=201)
def create_post(data: PostCreate, user: CurrentUser, db: Session = Depends(get_db)):
    post = Post(author_id=user.id, text=data.text)
    db.add(post)
    db.commit()
    return get_post_out(db, post.id, user.id)


@router.delete("/{post_id}", status_code=204)
def delete_post(post_id: int, user: CurrentUser, db: Session = Depends(get_db)):
    post = get_post_or_404(db, post_id)
    if user.role != "admin" and post.author_id != user.id:
        raise HTTPException(status_code=403, detail="Недостаточно прав")
    db.delete(post)  # лайки и комментарии удаляет база (ON DELETE CASCADE)
    db.commit()


@router.post("/{post_id}/like", response_model=PostOut)
def like_post(post_id: int, user: CurrentUser, db: Session = Depends(get_db)):
    get_post_or_404(db, post_id)
    user_id = user.id
    if db.get(PostLike, (user_id, post_id)) is None:
        db.add(PostLike(user_id=user_id, post_id=post_id))
        try:
            db.commit()
        except IntegrityError:  # лайк уже поставлен параллельным запросом
            db.rollback()
    return get_post_out(db, post_id, user_id)


@router.delete("/{post_id}/like", response_model=PostOut)
def unlike_post(post_id: int, user: CurrentUser, db: Session = Depends(get_db)):
    get_post_or_404(db, post_id)
    user_id = user.id
    like = db.get(PostLike, (user_id, post_id))
    if like is not None:
        db.delete(like)
        db.commit()
    return get_post_out(db, post_id, user_id)


@router.get("/{post_id}/comments", response_model=list[CommentOut])
def list_post_comments(post_id: int, user: CurrentUser, db: Session = Depends(get_db)):
    get_post_or_404(db, post_id)
    return list_comments(db, Comment.post_id == post_id)


@router.post("/{post_id}/comments", response_model=CommentOut, status_code=201)
def add_post_comment(post_id: int, data: CommentCreate, user: CurrentUser, db: Session = Depends(get_db)):
    get_post_or_404(db, post_id)
    return create_comment(db, user.id, data.text, post_id=post_id)
