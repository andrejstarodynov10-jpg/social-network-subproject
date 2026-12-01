from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.routers import announcements, auth, comments, news, posts, users

app = FastAPI(title="Social network API")

# CORS: фронтенд (localhost:5173) и бэкенд (localhost:8000) — разные «источники».
# credentials=True нужен, чтобы браузер отправлял cookie сессии.
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"^http://(localhost|127\.0\.0\.1)(:\d+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(posts.router)
app.include_router(comments.router)
app.include_router(news.router)
app.include_router(announcements.router)

# Картинки новостей отдаются по адресу /uploads/<имя файла>
settings.uploads_dir.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.uploads_dir), name="uploads")


@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    """Проверка: приложение работает и база данных отвечает."""
    db.execute(text("SELECT 1"))
    return {"status": "ok"}
