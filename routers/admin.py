"""Админ-панель: страница и API управления сайтом"""
from fastapi import APIRouter, Request, HTTPException

from database import get_connection
from security import get_current_user

router = APIRouter(tags=["admin"])

# ===== ОБЩИЙ ПРОПУСК ДЛЯ ВСЕХ АДМИН-РУЧЕК =====
def require_admin(request: Request):
    """Проверяет, что запрос от администратора. Иначе — 403."""
    user = get_current_user(request)
    if not user or user["username"] != "admin":
        raise HTTPException(status_code=403, detail="Доступ запрещён")
    return user




@router.delete("/api/admin/users/{user_id}")
async def admin_delete_user(user_id: int, request: Request):
    """Удалить пользователя (только для админа) — каскадно удаляет все его данные"""
    user = get_current_user(request)
    if not user or user["username"] != "admin":
        raise HTTPException(status_code=403, detail="Доступ запрещён")

    conn = get_connection()

    # 1. Не даём удалить самого себя
    if user["id"] == user_id:
        conn.close()
        raise HTTPException(status_code=400, detail="Нельзя удалить самого себя")

    # 2. Находим username удаляемого пользователя (нужен для удаления событий)
    target = conn.execute("SELECT username FROM users WHERE id = ?", (user_id,)).fetchone()
    if not target:
        conn.close()
        raise HTTPException(status_code=404, detail="Пользователь не найден")

    target_username = target["username"]

    # 3. Получаем список ID событий пользователя (нужен для удаления регистраций на них)
    event_ids = conn.execute(
        "SELECT id FROM events WHERE creator_username = ?",
        (target_username,)
    ).fetchall()
    event_ids = [row["id"] for row in event_ids]

    # 4. Удаляем записи других людей на события удаляемого пользователя
    if event_ids:
        placeholders = ",".join(["?"] * len(event_ids))
        conn.execute(
            f"DELETE FROM registrations WHERE event_id IN ({placeholders})",
            event_ids
        )

    # 5. Удаляем записи САМОГО пользователя на чужие события
    conn.execute("DELETE FROM registrations WHERE username = ?", (target_username,))

    # 6. Удаляем все события пользователя
    conn.execute("DELETE FROM events WHERE creator_username = ?", (target_username,))

    # 7. Удаляем самого пользователя
    conn.execute("DELETE FROM users WHERE id = ?", (user_id,))

    conn.commit()
    conn.close()

    return {
        "message": f"Пользователь {target_username} и все его данные удалены",
        "deleted_events": len(event_ids)
    }
