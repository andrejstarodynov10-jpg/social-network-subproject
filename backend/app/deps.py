from datetime import datetime, timezone
from typing import Annotated

from fastapi import Cookie, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import User, UserSession
from app.security import hash_token


def get_current_user(
    db: Session = Depends(get_db),
    session_id: str | None = Cookie(default=None, alias=settings.session_cookie_name),
) -> User:
    """Определяет, кто делает запрос, по cookie сессии. Нет входа — ошибка 401."""
    if not session_id:
        raise HTTPException(status_code=401, detail="Требуется вход")

    session = db.scalar(
        select(UserSession).where(UserSession.token_hash == hash_token(session_id))
    )
    if session is None:
        raise HTTPException(status_code=401, detail="Требуется вход")

    if session.expires_at < datetime.now(timezone.utc):
        db.delete(session)  # сессия истекла
        db.commit()
        raise HTTPException(status_code=401, detail="Требуется вход")

    user = db.get(User, session.user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="Требуется вход")
    return user


def get_current_admin(user: User = Depends(get_current_user)) -> User:
    """Пускает только администратора, остальным — ошибка 403."""
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Недостаточно прав")
    return user


# Короткие записи для обработчиков: user: CurrentUser, admin: CurrentAdmin
CurrentUser = Annotated[User, Depends(get_current_user)]
CurrentAdmin = Annotated[User, Depends(get_current_admin)]
