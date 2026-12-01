"""Контракт ответа API бронирований (pydantic): лишние поля и неверные типы — ошибка."""
from datetime import date

from pydantic import BaseModel, ConfigDict


class BookingDates(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    checkin: str
    checkout: str

    def as_dates(self) -> tuple[date, date]:
        return date.fromisoformat(self.checkin), date.fromisoformat(self.checkout)


class Booking(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    firstname: str
    lastname: str
    totalprice: int
    depositpaid: bool
    bookingdates: BookingDates
    additionalneeds: str | None = None


class CreatedBooking(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    bookingid: int
    booking: Booking
