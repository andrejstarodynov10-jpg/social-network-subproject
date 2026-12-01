from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app import models  # noqa: F401  (импорт нужен, чтобы Alembic увидел все модели)
from app.config import settings
from app.database import Base

config = context.config

# Адрес базы берём из настроек проекта (из .env), а не из alembic.ini.
# Знак % в конфиге удваивается, иначе пароль с % вызовет ошибку.
config.set_main_option("sqlalchemy.url", settings.database_url.replace("%", "%%"))

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# По этим метаданным Alembic сравнивает модели с реальной базой (autogenerate)
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Режим без подключения: Alembic только выводит SQL."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Обычный режим: подключаемся к базе и применяем миграции."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()