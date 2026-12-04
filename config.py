import os

UI_BASE_URL = os.getenv("UI_BASE_URL", "https://www.saucedemo.com")
API_BASE_URL = os.getenv("API_BASE_URL", "https://restful-booker.herokuapp.com")
HEADLESS = os.getenv("HEADLESS", "1") != "0"

# если PAYMENTS_URL не задан, сервис поднимется сам (см. conftest.py)
PAYMENTS_URL = os.getenv("PAYMENTS_URL")
DATABASE_URL = os.getenv("DATABASE_URL")
API_KEY = os.getenv("API_KEY", "demo-key")
