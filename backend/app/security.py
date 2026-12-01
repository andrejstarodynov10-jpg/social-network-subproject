import hashlib
import secrets

from pwdlib import PasswordHash

# Argon2 — современный алгоритм хеширования паролей (рекомендован в документации FastAPI)
_password_hash = PasswordHash.recommended()

# «Пустышка» для проверки несуществующего логина: время ответа не выдаёт, есть ли такой логин
DUMMY_HASH = _password_hash.hash("dummy-password")


def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return _password_hash.verify(password, password_hash)


def generate_token() -> str:
    """Случайный токен сессии. Он уходит в cookie браузера."""
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """В базе хранится только хеш токена (SHA-256, 64 символа):
    даже если базу украдут, по ней нельзя войти в чужой аккаунт."""
    return hashlib.sha256(token.encode()).hexdigest()
