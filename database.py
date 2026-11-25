import sqlite3
from datetime import datetime, timedelta

DB_NAME = "app.db"
def get_connection():
    """Открывает соединение с базой данных"""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row  # строки БД будут вести себя как словари
    return conn


def init_db():
    """Создаёт таблицы событий и пользователей, если их ещё нет"""
    conn = get_connection()

    # Таблица событий (уже была)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            date TEXT NOT NULL,
            address TEXT NOT NULL,
            category TEXT NOT NULL,
            lat REAL,
            lng REAL,
            creator_username TEXT
        )
    """)

    # НОВАЯ: таблица пользователей
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            hashed_password TEXT NOT NULL,
            telegram TEXT,
            vk TEXT
        )
    """)


    # Таблица регистраций: кто на какое событие записался
    conn.execute("""
        CREATE TABLE IF NOT EXISTS registrations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            event_id INTEGER NOT NULL,
            UNIQUE(username, event_id)
        )
    """)

    conn.commit()
    conn.close()



def fill_test_data():
    """Заполняет базу тестовыми событиями (даты в машинном формате)"""
    conn = get_connection()
    count = conn.execute("SELECT COUNT(*) FROM events").fetchone()[0]

    if count == 0:
        now = datetime.now()  # текущий момент

        # 4 даты относительно СЕГОДНЯ: сегодня вечером, +2 дня, +12 дней и 3 дня НАЗАД
        dates = [
            now.replace(hour=19, minute=0, second=0),                          # сегодня 19:00
            (now + timedelta(days=2)).replace(hour=12, minute=0, second=0),    # через 2 дня
            (now + timedelta(days=12)).replace(hour=18, minute=0, second=0),   # через 12 дней
            (now - timedelta(days=3)).replace(hour=19, minute=0, second=0),    # ПРОШЕДШЕЕ событие
        ]

        test_events = [
            ("Концерт сегодня", "Живая музыка и фудкорт", dates[0],
             "Москва, ул. Крымский Вал, 2 (Парк Горького)", "social", 55.731163, 37.606632, "admin"),
            ("Выставка искусства", "Работы молодых художников", dates[1],
             "Москва, ул. Крымский Вал, 9/32 (Гараж)", "social", 55.741469, 37.620623, "admin"),
            ("Вечер знакомств", "Настольные игры и общение", dates[2],
             "Москва, ул. Арбат, 10", "dating", 55.752, 37.592, "admin"),
            ("Прошедший концерт", "Меня не должно быть видно на карте!", dates[3],
             "Москва, Красная площадь", "social", 55.754, 37.620, "admin"),
        ]

        for title, desc, dt, address, category, lat, lng, creator in test_events:
            iso = dt.strftime("%Y-%m-%d %H:%M:%S")  # превращаем datetime в строку
            print(f"📅 Создаю событие: {title} | date = {iso}")
            conn.execute(
                "INSERT INTO events (title, description, date, address, category, lat, lng, creator_username) VALUES (?,?,?,?,?,?,?,?)",
                (title, desc, iso, address, category, lat, lng, creator)
            )
        conn.commit()
        print("✅ Тестовые события созданы")
    else:
        print(f"ℹ️ В базе уже есть события ({count} шт.) — тестовые не добавляю")

    conn.close()