
"""Маршруты событий: карта, создание, удаление, записи"""
from datetime import datetime, timedelta
from fastapi import APIRouter, HTTPException, Request, Query
from database import get_connection
from geocoder import geocode_address, validate_address
from models import Event
from security import get_current_user
from typing import Optional


router = APIRouter(tags=["events"])


@router.get("/api/validate-address")
async def validate_address_api(address: str = Query(...)):
    """HTTP-обёртка над сервисной функцией validate_address"""
    is_valid = await validate_address(address)
    return {"valid": is_valid}


@router.get("/api/events")
async def get_events(request: Request, filter: Optional[str] = None, custom_date: Optional[str] = None):
    """
    Получить события с фильтрами:
    - filter: 'today' | 'week' | 'month' | 'custom' | пусто (все будущие)
    - custom_date: дата в формате YYYY-MM-DD (для filter='custom')
    """
    user = get_current_user(request)
    conn = get_connection()

    now = datetime.now()

    # Базовое правило: показываем ТОЛЬКО будущие события
    query = "SELECT * FROM events WHERE date >= ?"
    params = [now.strftime("%Y-%m-%d %H:%M:%S")]

    # Применяем фильтр, если он указан
    if filter == 'today':
        # Только сегодня: от сейчас до конца суток (до 00:00 завтра)
        tomorrow = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0)
        query += " AND date < ?"
        params.append(tomorrow.strftime("%Y-%m-%d %H:%M:%S"))
        print(f"📅 Фильтр 'today': с {params[0]} до {params[1]}")

    elif filter == 'week':
        # Ближайшие 7 дней
        week_later = (now + timedelta(days=7)).replace(hour=0, minute=0, second=0)
        query += " AND date < ?"
        params.append(week_later.strftime("%Y-%m-%d %H:%M:%S"))
        print(f"📅 Фильтр 'week': с {params[0]} до {params[1]}")

    elif filter == 'month':
        # До конца текущего месяца
        first_day_next_month = (now.replace(day=28) + timedelta(days=4)).replace(day=1, hour=0, minute=0, second=0)
        query += " AND date < ?"
        params.append(first_day_next_month.strftime("%Y-%m-%d %H:%M:%S"))
        print(f"📅 Фильтр 'month': до {params[1]}")

    elif filter == 'custom' and custom_date:
        # Конкретный день: от его начала (00:00:00) до начала следующего дня
        day = datetime.strptime(custom_date, "%Y-%m-%d")
        next_day = day + timedelta(days=1)
        query += " AND date >= ? AND date < ?"
        params.append(day.strftime("%Y-%m-%d %H:%M:%S"))
        params.append(next_day.strftime("%Y-%m-%d %H:%M:%S"))
        print(f"📅 Фильтр 'custom': {params[0]} — {params[1]}")

    # Сортируем по дате (самые ранние сверху)
    query += " ORDER BY date ASC"

    rows = conn.execute(query, params).fetchall()
    events = [dict(row) for row in rows]

    print(f"✅ Найдено событий: {len(events)}")
    for e in events:
        print(f"   - {e['title']} | {e['date']}")

    # Для каждого события добавляем счётчик участников и статус записи
    for event in events:
        count = conn.execute(
            "SELECT COUNT(*) FROM registrations WHERE event_id = ?",
            (event["id"],)
        ).fetchone()[0]
        event["participants_count"] = count

        if user:
            reg = conn.execute(
                "SELECT id FROM registrations WHERE event_id = ? AND username = ?",
                (event["id"], user["username"])
            ).fetchone()
            event["is_registered"] = reg is not None
        else:
            event["is_registered"] = False

    conn.close()
    return events

@router.post("/api/events")
async def create_event(event: Event, request: Request):
    user = get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Необходимо войти в систему")

    lat, lng = await geocode_address(event.address)

    conn = get_connection()
    cursor = conn.execute(
        "INSERT INTO events (title, description, date, address, category, lat, lng, creator_username) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (event.title, event.description, event.date, event.address, event.category, lat, lng, user["username"])
    )
    conn.commit()
    new_id = cursor.lastrowid  # ID, который присвоила база
    conn.close()

    return {"message": "Событие успешно добавлено!", "event_id": new_id}


@router.delete("/api/events/{event_id}")
async def delete_event(event_id: int, request: Request):
    user = get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Необходимо войти в систему")

    conn = get_connection()
    row = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()

    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Событие не найдено")

    if row["creator_username"] != user["username"]:
        conn.close()
        raise HTTPException(status_code=403, detail="Вы можете удалять только свои собственные события!")

    conn.execute("DELETE FROM events WHERE id = ?", (event_id,))
    conn.commit()
    conn.close()
    return {"message": "Событие успешно удалено!"}



@router.post("/api/events/{event_id}/register")
async def register_to_event(event_id: int, request: Request):
    """Записать текущего пользователя на событие"""
    user = get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Необходимо войти в систему")

    conn = get_connection()

    # 1. Существует ли событие?
    event = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
    if not event:
        conn.close()
        raise HTTPException(status_code=404, detail="Событие не найдено")

    # 2. Нельзя записаться на собственное событие
    if event["creator_username"] == user["username"]:
        conn.close()
        raise HTTPException(status_code=400, detail="Это ваше собственное событие")

    # 3. Уже записан?
    existing = conn.execute(
        "SELECT id FROM registrations WHERE event_id = ? AND username = ?",
        (event_id, user["username"])
    ).fetchone()
    if existing:
        conn.close()
        raise HTTPException(status_code=400, detail="Вы уже записаны на это событие")

    # 4. Записываем!
    conn.execute(
        "INSERT INTO registrations (username, event_id) VALUES (?, ?)",
        (user["username"], event_id)
    )
    conn.commit()
    conn.close()

    return {"message": "Вы записаны на событие!"}

@router.delete("/api/events/{event_id}/unregister")
async def unregister_from_event(event_id: int, request: Request):
    """Отменить запись текущего пользователя на событие"""
    user = get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Необходимо войти в систему")

    conn = get_connection()

    # Ищем регистрацию этого пользователя
    reg = conn.execute(
        "SELECT id FROM registrations WHERE event_id = ? AND username = ?",
        (event_id, user["username"])
    ).fetchone()

    if not reg:
        conn.close()
        raise HTTPException(status_code=404, detail="Вы не записаны на это событие")

    conn.execute("DELETE FROM registrations WHERE id = ?", (reg["id"],))
    conn.commit()
    conn.close()

    return {"message": "Запись отменена"}