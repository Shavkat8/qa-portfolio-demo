import random
from datetime import date, timedelta


def new_booking(**fields):
    checkin = date.today() + timedelta(days=random.randint(10, 60))
    booking = {
        "firstname": "Autotest",
        "lastname": f"Demo{random.randint(1000, 9999)}",
        "totalprice": random.randint(50, 500),
        "depositpaid": True,
        "bookingdates": {"checkin": str(checkin), "checkout": str(checkin + timedelta(days=5))},
        "additionalneeds": "Breakfast",
    }
    booking.update(fields)
    return booking
