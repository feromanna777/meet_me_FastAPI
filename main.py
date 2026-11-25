

from datetime import datetime, timedelta

from fastapi import FastAPI, HTTPException
from fastapi.templating import Jinja2Templates
from fastapi.requests import Request
from fastapi.responses import JSONResponse # Нужно, чтобы мы могли устанавливать Cookies
from models import Event, UserCreate, UserLogin, UserUpdate

from database import get_connection, init_db, fill_test_data
from contextlib import asynccontextmanager

from security import (
    get_current_user,
    get_password_hash,
    verify_password,
    create_access_token,
    set_auth_cookie,
)
from routers import admin
from geocoder import geocode_address, validate_address, YANDEX_MAPS_KEY
from routers import events
from routers import pages

#!
from fastapi.staticfiles import StaticFiles








@asynccontextmanager
async def lifespan(app: FastAPI):
    # выполняется ОДИН раз при запуске сервера
    init_db()
    fill_test_data()
    app.state.start_time = datetime.now()
    print("🚀 Сервер готов!")
    yield          # здесь сервер работает
    # выполнится при остановке сервера (можно закрыть соединения и т.п.)

app = FastAPI(lifespan=lifespan)
templates = Jinja2Templates(directory="templates")
app.include_router(events.router)
app.include_router(pages.router)
app.include_router(admin.router)

#!
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/create_event")
async def admin_page(request: Request):
    user = get_current_user(request)
    print(user)
    return templates.TemplateResponse("create_event.html", {"request": request, "user": user})



# === МАРШРУТЫ АВТОРИЗАЦИИ ===
@app.post("/api/register")
async def register(user_data: UserCreate):
    """Регистрация нового пользователя"""
    conn = get_connection()

    # Проверяем уникальность логина (без учёта регистра)
    existing = conn.execute(
        "SELECT id FROM users WHERE LOWER(username) = LOWER(?)",
        (user_data.username,)
    ).fetchone()

    if existing:
        conn.close()
        raise HTTPException(status_code=400, detail="Этот логин уже занят. Пожалуйста, выберите другой.")

    # Создаём пользователя в БД
    hashed = get_password_hash(user_data.password)
    conn.execute(
        "INSERT INTO users (username, hashed_password) VALUES (?, ?)",
        (user_data.username, hashed)
    )
    conn.commit()
    conn.close()

    # Выдаём токен
    access_token = create_access_token(data={"sub": user_data.username})
    response = JSONResponse(content={"message": "Регистрация успешна!"})
    response.set_cookie(key="access_token", value=access_token, httponly=True)
    return response


@app.post("/api/login")
async def login(user_data: UserLogin):
    """Вход в систему"""
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM users WHERE username = ?",
        (user_data.username,)
    ).fetchone()
    conn.close()

    if not row or not verify_password(user_data.password, row["hashed_password"]):
        raise HTTPException(status_code=400, detail="Неверный логин или пароль")

    access_token = create_access_token(data={"sub": row["username"]})
    response = JSONResponse(content={"message": "Вход успешен!"})
    response.set_cookie(key="access_token", value=access_token, httponly=True)
    return response


#МАРШРУТЫ ДЛЯ HTML-СТРАНИЦ







@app.get("/logout")
async def logout():
    """Выход из системы (удаляем токен из Cookie)"""
    from fastapi.responses import RedirectResponse
    response = RedirectResponse(url="/", status_code=302)
    response.delete_cookie("access_token")
    return response


@app.post("/api/profile/update")
async def update_profile(user_update: UserUpdate, request: Request):
    """Обновление профиля пользователя (Telegram и VK)"""
    user = get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Не авторизован")

    conn = get_connection()

    # Собираем список обновляемых полей
    updates = []
    params = []

    if user_update.telegram is not None:
        updates.append("telegram = ?")
        params.append(user_update.telegram)

    if user_update.vk is not None:
        updates.append("vk = ?")
        params.append(user_update.vk)

    # Если есть что обновлять — делаем UPDATE в БД
    if updates:
        params.append(user["username"])
        query = f"UPDATE users SET {', '.join(updates)} WHERE username = ?"
        conn.execute(query, params)
        conn.commit()

    conn.close()
    return {"message": "Профиль обновлён!"}


print("📇 Всего маршрутов в app после слияния:", len(app.routes))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)


