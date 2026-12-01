# Создание первого администратора. Запуск из папки backend:
#     .\.venv\Scripts\python.exe -m app.create_admin
import getpass
import re

from sqlalchemy import func, select

from app.database import SessionLocal
from app.models import User
from app.security import hash_password


def main() -> None:
    username = input("Логин администратора (латиница, цифры, _; 3-30 символов): ").strip()
    if not re.fullmatch(r"[A-Za-z0-9_]{3,30}", username):
        print("Некорректный логин.")
        return

    password = getpass.getpass("Пароль (от 8 символов): ")
    if len(password) < 8 or len(password) > 128:
        print("Пароль должен быть от 8 до 128 символов.")
        return
    if password != getpass.getpass("Повторите пароль: "):
        print("Пароли не совпадают.")
        return

    display_name = input("Имя для отображения (Enter — как логин): ").strip() or username

    with SessionLocal() as db:
        exists = db.scalar(select(User.id).where(func.lower(User.username) == username.lower()))
        if exists is not None:
            print("Такой логин уже есть.")
            return
        db.add(
            User(
                username=username,
                password_hash=hash_password(password),
                display_name=display_name[:50],
                bio="",
                role="admin",
            )
        )
        db.commit()
    print(f"Администратор {username} создан.")


if __name__ == "__main__":
    main()
