"""Настройки прогона: URL стендов и параметры браузера берутся из переменных окружения."""
import os

UI_BASE_URL = os.getenv("UI_BASE_URL", "https://www.saucedemo.com")
API_BASE_URL = os.getenv("API_BASE_URL", "https://restful-booker.herokuapp.com")
HEADLESS = os.getenv("HEADLESS", "1") != "0"
TIMEOUT_MS = int(os.getenv("TIMEOUT_MS", "15000"))

# Payments API (app/): если PAYMENTS_URL не задан, тесты сами поднимают сервис на SQLite
PAYMENTS_URL = os.getenv("PAYMENTS_URL")
PAYMENTS_DB_URL = os.getenv("DATABASE_URL")
PAYMENTS_API_KEY = os.getenv("API_KEY", "demo-key")
