from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import CurrentUser
from app.models import Post, User
from app.schemas import PostOut, UserOut, UserUpdate
from app.services import post_select, to_post_out

router = APIRouter(prefix="/api/users", tags=["users"])


@router.patch("/me", response_model=UserOut)
def update_me(data: UserUpdate, user: CurrentUser, db: Session = Depends(get_db)):
    # Меняем только те поля, которые пришли (не null)
    if data.display_name is not None:
        user.display_name = data.display_name
    if data.bio is not None:
        user.bio = data.bio
    db.commit()
    db.refresh(user)
    return user


@router.get("/{user_id}", response_model=UserOut)
def get_user(user_id: int, user: CurrentUser, db: Session = Depends(get_db)):
    found = db.get(User, user_id)
    if found is None:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    return found


@router.get("/{user_id}/posts", response_model=list[PostOut])
def user_posts(
    user_id: int,
    user: CurrentUser,
    db: Session = Depends(get_db),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    if db.get(User, user_id) is None:
        raise HTTPException(status_code=404, detail="Пользователь не найден")
    rows = db.execute(
        post_select(user.id)
        .where(Post.author_id == user_id)
        .order_by(Post.created_at.desc(), Post.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return [to_post_out(row) for row in rows]
