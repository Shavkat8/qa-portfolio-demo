"""Настройки прогона: URL стендов и параметры браузера берутся из переменных окружения."""
import os

UI_BASE_URL = os.getenv("UI_BASE_URL", "https://www.saucedemo.com")
API_BASE_URL = os.getenv("API_BASE_URL", "https://restful-booker.herokuapp.com")
HEADLESS = os.getenv("HEADLESS", "1") != "0"
TIMEOUT_MS = int(os.getenv("TIMEOUT_MS", "15000"))
