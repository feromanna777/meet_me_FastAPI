"""Схемы данных (pydantic-модели) для запросов"""
from pydantic import BaseModel
from typing import Optional


# === МОДЕЛЬ СОБЫТИЯ ===
class Event(BaseModel):
    id: Optional[int] = None  # Теперь необязательное (сервер сам присвоит)
    title: str  # Название
    description: str  # Описание
    date: str  # Дата и время (формат: "29 августа 2026, 19:00")
    address: str  # Адрес (например: "Москва, Парк Горького")
    category: str  # НОВОЕ ПОЛЕ: "social" или "dating"
    lat: Optional[float] = None  # Широта (заполнится автоматически)
    lng: Optional[float] = None  # Долгота (заполнится автоматически)
    creator_username: Optional[str] = None





class UserUpdate(BaseModel):
    telegram: Optional[str] = None
    vk: Optional[str] = None


# МОДЕЛИ ДЛЯ ЗАПРОСОВ (То, что присылает браузер)
class UserCreate(BaseModel):
    username: str
    password: str

class UserLogin(BaseModel):
    username: str
    password: str
