"""HTML-страницы сайта (витрина)"""
from fastapi import APIRouter, Request, HTTPException
from core import templates
from security import get_current_user
from database import get_connection
router = APIRouter(tags=["pages"])


@router.get("/")
async def root(request: Request):
    user = get_current_user(request)
    return templates.TemplateResponse("index.html", {"request": request, "user": user}) # <-- Передаем его в HTML


@router.get("/register")
async def register_page(request: Request):
    """Страница регисстрации"""
    return templates.TemplateResponse("register.html", {"request": request})

@router.get("/login")
async def login_page(request: Request):
    """Страница входа"""
    return templates.TemplateResponse("login.html", {"request": request})


@router.get("/profile")
async def profile_page(request: Request):
    """Страница профиля (только для авторизованных)"""
    user = get_current_user(request)

    if not user:
        from fastapi.responses import RedirectResponse
        return RedirectResponse(url="/login")

    conn = get_connection()

    # 1. События, которые СОЗДАЛ пользователь
    created_rows = conn.execute("""
        SELECT e.*, 
               (SELECT COUNT(*) FROM registrations WHERE event_id = e.id) as participants_count
        FROM events e
        WHERE e.creator_username = ?
        ORDER BY e.date DESC
    """, (user["username"],)).fetchall()
    created_events = [dict(row) for row in created_rows]

    # 2. События, на которые пользователь ЗАПИСАН (но не является создателем)
    registered_rows = conn.execute("""
        SELECT e.*, r.id as registration_id,
               (SELECT COUNT(*) FROM registrations WHERE event_id = e.id) as participants_count
        FROM events e
        JOIN registrations r ON e.id = r.event_id
        WHERE r.username = ? AND e.creator_username != ?
        ORDER BY e.date
    """, (user["username"], user["username"])).fetchall()
    registered_events = [dict(row) for row in registered_rows]

    conn.close()

    return templates.TemplateResponse("profile.html", {
        "request": request,
        "user": user,
        "created_events": created_events,       # ← Новый список
        "registered_events": registered_events  # ← Переименованный список
    })



@router.get("/admin")
async def admin_panel(request: Request):
    """Панель администратора (только для пользователя admin)"""
    user = get_current_user(request)

    if not user:
        from fastapi.responses import RedirectResponse
        return RedirectResponse(url="/login")

    # Проверка: только пользователь "admin" может заходить
    if user["username"] != "admin":
        raise HTTPException(status_code=403, detail="Доступ запрещён. Только для администратора.")

    conn = get_connection()

    # Статистика
    users_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    events_count = conn.execute("SELECT COUNT(*) FROM events").fetchone()[0]
    registrations_count = conn.execute("SELECT COUNT(*) FROM registrations").fetchone()[0]

    # Все пользователи
    users = conn.execute("SELECT id, username, telegram, vk FROM users ORDER BY id DESC").fetchall()
    users = [dict(u) for u in users]

    # Все события (включая прошедшие)
    events = conn.execute("""
        SELECT e.*, 
               (SELECT COUNT(*) FROM registrations WHERE event_id = e.id) as participants_count
        FROM events e
        ORDER BY e.date DESC
    """).fetchall()
    events = [dict(e) for e in events]

    conn.close()

    return templates.TemplateResponse("admin.html", {
        "request": request,
        "user": user,
        "users": users,
        "events": events,
        "stats": {
            "users_count": users_count,
            "events_count": events_count,
            "registrations_count": registrations_count
        }
    })


