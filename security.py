"""Безопасность: пароли, JWT-токены, определение текущего пользователя"""
import os
from datetime import datetime, timedelta

import bcrypt
import jwt
from dotenv import load_dotenv
from fastapi import HTTPException, Request

from database import get_connection

load_dotenv()



# API ключи:
YANDEX_GEOCODER_KEY = os.getenv("YANDEX_GEOCODER_KEY")
YANDEX_VALIDATE_KEY = os.getenv("YANDEX_VALIDATE_KEY")
YANDEX_MAPS_KEY = os.getenv("YANDEX_MAPS_KEY")
SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # Токен живет 24 часа
YANDEX_SUGGEST_KEY = os.getenv("YANDEX_SUGGEST_KEY")
IS_PRODUCTION = os.getenv("ENV") == "production"     # на боевом сервере включим secure-куки


# ПАРОЛИ
def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Проверяет пароль"""
    return bcrypt.checkpw(
        plain_password.encode('utf-8'),
        hashed_password.encode('utf-8')
    )

def get_password_hash(password: str) -> str:
    """Шифрует пароль"""
    return bcrypt.hashpw(
        password.encode('utf-8'),
        bcrypt.gensalt()
    ).decode('utf-8')

#JWT-ТОКЕН
def create_access_token(data: dict, expires_delta: timedelta | None = None):
    """Создает JWT токен (цифровой пропуск)"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)

    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt



#Получает текущего пользователя

def get_current_user(request: Request):
    """Получает текущего пользователя из токена и базы данных"""
    token = request.cookies.get("access_token")
    if not token:
        return None

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            return None
    except jwt.PyJWTError:
        return None

    # Ищем пользователя в базе данных (вместо users_db)
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM users WHERE username = ?",
        (username,)
    ).fetchone()
    conn.close()

    if not row:
        return None

    # Возвращаем как словарь
    return dict(row)

# ПРАВА И КУКИ
def set_auth_cookie(response, token: str):
    """Выдаёт браузеру пропуск с полным набором защитных флагов"""
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,                    # JS не прочитает (защита от XSS)
        secure=IS_PRODUCTION,             # только HTTPS
        samesite="lax",                   # не уедет на чужие сайты (защита от CSRF)
        max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )
    return response