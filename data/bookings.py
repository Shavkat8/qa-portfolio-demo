"""Генерация тестовых данных для API бронирований."""
import random
from datetime import date, timedelta


def new_booking(**overrides) -> dict:
    checkin = date.today() + timedelta(days=random.randint(10, 60))
    data = {
        "firstname": "Autotest",
        "lastname": f"Demo{random.randint(1000, 9999)}",
        "totalprice": random.randint(50, 500),
        "depositpaid": True,
        "bookingdates": {"checkin": checkin.isoformat(), "checkout": (checkin + timedelta(days=5)).isoformat()},
        "additionalneeds": "Breakfast",
    }
    data.update(overrides)
    return data
