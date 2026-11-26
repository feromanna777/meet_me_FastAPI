import os
from dotenv import load_dotenv
import httpx  # Для запросов к геокодеру Яндекса
from fastapi import FastAPI, HTTPException
load_dotenv()

# ===== КОНСТАНТЫ ВНЕШНИХ СЕРВИСОВ =====
YANDEX_GEOCODER_KEY = os.getenv("YANDEX_GEOCODER_KEY")
YANDEX_VALIDATE_KEY = os.getenv("YANDEX_VALIDATE_KEY")
YANDEX_MAPS_KEY = os.getenv("YANDEX_MAPS_KEY")




async def geocode_address(address: str) -> tuple[float, float]:
    """
    Преобразует адрес в координаты через Яндекс.Геокодер.
    С добавлением заголовка Referer для обхода строгой проверки API-ключа.
    """
    # === ОТЛАДКА ===
    print(f"🔍 Адрес для геокодинга: '{address}'")
    # ===============

    API_KEY = YANDEX_GEOCODER_KEY
    url = "https://geocode-maps.yandex.ru/1.x/"

    params = {
        "apikey": API_KEY,
        "geocode": address,
        "format": "json",
        "lang": "ru_RU"
    }

    headers = {
        "Referer": "http://localhost"
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url, params=params, headers=headers)

            # === ОТЛАДКА ===
            print(f"🔍 Статус ответа: {response.status_code}")
            print(f"🔍 Текст ответа: {response.text[:300]}")
            # ===============

            if response.status_code != 200:
                print(f"⚠️ Ошибка API Яндекса: {response.status_code} - {response.text[:150]}")
                raise HTTPException(status_code=400, detail=f"Не удалось найти адрес: {address}")

            data = response.json()
            feature_member = data.get("response", {}).get("GeoObjectCollection", {}).get("featureMember", [])

            if not feature_member:
                print(f"⚠️ Адрес не найден в Яндекс.Картах: '{address}'")
                raise HTTPException(status_code=400, detail=f"Не удалось найти адрес: {address}")

            pos = feature_member[0]["GeoObject"]["Point"]["pos"]
            lng, lat = map(float, pos.split())

            print(f"✅ Успешно геокодирован: '{address}' -> lat: {lat}, lng: {lng}")
            return lat, lng

    except Exception as e:
        print(f"❌ Исключение при геокодинге '{address}': {e}")
        raise HTTPException(status_code=400, detail=f"Не удалось найти адрес: {address}")



async def validate_address(address: str):
    """Проверяет, существует ли адрес на карте"""
    API_KEY = YANDEX_VALIDATE_KEY

    # Пробуем найти адрес через прямое геокодирование
    url = f"https://geocode-maps.yandex.ru/v1/?apikey={API_KEY}&geocode={address}&format=json"

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url)
            data = response.json()

            feature_member = data.get("response", {}).get("GeoObjectCollection", {}).get("featureMember", [])

            if feature_member:
                return {"valid": True}
            else:
                return {"valid": False}
    except:
        return {"valid": False}