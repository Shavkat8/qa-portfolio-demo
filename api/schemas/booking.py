from pydantic import BaseModel


class BookingDates(BaseModel, extra="forbid", strict=True):
    checkin: str
    checkout: str


class Booking(BaseModel, extra="forbid", strict=True):
    firstname: str
    lastname: str
    totalprice: int
    depositpaid: bool
    bookingdates: BookingDates
    additionalneeds: str | None = None


class CreatedBooking(BaseModel, extra="forbid", strict=True):
    bookingid: int
    booking: Booking
