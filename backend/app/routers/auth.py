from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.deps import CurrentUser
from app.models import User, UserSession
from app.schemas import UserLogin, UserOut, UserRegister
from app.security import (
    DUMMY_HASH,
    generate_token,
    hash_password,
    hash_token,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


def start_session(db: Session, user: User, response: Response) -> None:
    """Создаёт сессию в базе и отправляет браузеру cookie с токеном."""
    token = generate_token()
    db.add(
        UserSession(
            token_hash=hash_token(token),
            user_id=user.id,
            expires_at=datetime.now(timezone.utc) + timedelta(days=settings.session_days),
        )
    )
    db.commit()
    response.set_cookie(
        key=settings.session_cookie_name,
        value=token,
        max_age=settings.session_days * 24 * 3600,
        httponly=True,  # JavaScript не может прочитать cookie (защита от кражи через XSS)
        samesite="lax",
        secure=settings.cookie_secure,
    )


@router.post("/register", response_model=UserOut, status_code=201)
def register(data: UserRegister, response: Response, db: Session = Depends(get_db)):
    # Логин уникален без учёта регистра
    taken = db.scalar(select(User.id).where(func.lower(User.username) == data.username.lower()))
    if taken is not None:
        raise HTTPException(status_code=409, detail="Логин уже занят")

    display_name = (data.display_name or "").strip() or data.username
    user = User(
        username=data.username,
        password_hash=hash_password(data.password),
        display_name=display_name,
        bio="",
        role="user",
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        # Если два запроса с одним логином пришли одновременно, второй остановит база
        db.rollback()
        raise HTTPException(status_code=409, detail="Логин уже занят")
    db.refresh(user)

    start_session(db, user, response)
    return user


@router.post("/login", response_model=UserOut)
def login(data: UserLogin, response: Response, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(func.lower(User.username) == data.username.lower()))
    if user is None:
        verify_password(data.password, DUMMY_HASH)  # одинаковое время ответа
        raise HTTPException(status_code=401, detail="Неверный логин или пароль")
    if not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Неверный логин или пароль")

    start_session(db, user, response)
    return user


@router.post("/logout", status_code=204)
def logout(
    response: Response,
    user: CurrentUser,
    db: Session = Depends(get_db),
    session_id: str | None = Cookie(default=None, alias=settings.session_cookie_name),
):
    if session_id:
        db.execute(delete(UserSession).where(UserSession.token_hash == hash_token(session_id)))
        db.commit()
    response.delete_cookie(settings.session_cookie_name)


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser):
    return user
