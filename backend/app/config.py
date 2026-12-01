from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Настройки читаются из файла .env (он лежит в папке backend, в Git не попадает)
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Адрес базы данных; значение берётся из переменной DATABASE_URL
    database_url: str

    # Сессии: имя cookie и срок жизни (дни)
    session_cookie_name: str = "session_id"
    session_days: int = 7
    # В разработке (http) False. Когда сайт будет работать по https, ставим True.
    cookie_secure: bool = False

    # Папка для картинок новостей (backend/uploads) и ограничение размера (5 МБ)
    uploads_dir: Path = Path(__file__).resolve().parent.parent / "uploads"
    max_image_size: int = 5 * 1024 * 1024


settings = Settings()
