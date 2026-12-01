"""API-тесты учебного сервиса бронирований restful-booker."""
import allure
import pytest

from api.schemas.booking import Booking, CreatedBooking
from data.bookings import new_booking

# Публичный стенд herokuapp иногда отвечает 503/таймаутом при «холодном старте» и под нагрузкой других пользователей.
# Это не дефект проверяемой логики, поэтому — 2 перезапуска с паузой; каждый перезапуск виден в отчёте Allure.
# В собственных сервисах (tests/service) перезапусков нет: там нестабильность — это баг.
pytestmark = [pytest.mark.api, pytest.mark.flaky(reruns=2, reruns_delay=3)]


@allure.epic("API бронирований")
@allure.feature("CRUD")
class TestBookingCrud:
    @allure.title("POST /booking: 200, контракт ответа и данные совпадают")
    @allure.severity(allure.severity_level.BLOCKER)
    def test_create_booking(self, api, token):
        data = new_booking()
        resp = api.create(data)
        assert resp.status_code == 200, f"Код ответа: {resp.status_code}"
        created = CreatedBooking.model_validate(resp.json())
        assert created.booking.model_dump() == data, f"Данные не совпали: {created.booking}"
        api.delete(created.bookingid, token)

    @allure.title("GET /booking/{id}: контракт и даты заезда/выезда")
    def test_get_booking(self, api, booking):
        booking_id, data = booking
        resp = api.get(booking_id)
        assert resp.status_code == 200, f"Код ответа: {resp.status_code}"
        got = Booking.model_validate(resp.json())
        checkin, checkout = got.bookingdates.as_dates()
        assert checkin < checkout, f"Заезд {checkin} не раньше выезда {checkout}"
        assert got.lastname == data["lastname"], got

    @allure.title("PUT /booking/{id}: полное обновление")
    def test_update_booking(self, api, token, booking):
        booking_id, _ = booking
        new_data = new_booking(firstname="Updated", depositpaid=False)
        resp = api.update(booking_id, new_data, token)
        assert resp.status_code == 200, f"Код ответа: {resp.status_code}"
        assert Booking.model_validate(resp.json()).model_dump() == new_data

    @allure.title("PATCH /booking/{id}: частичное обновление цены")
    def test_patch_booking(self, api, token, booking):
        booking_id, data = booking
        resp = api.patch(booking_id, {"totalprice": 999}, token)
        assert resp.status_code == 200, f"Код ответа: {resp.status_code}"
        body = resp.json()
        assert body["totalprice"] == 999, body
        assert body["firstname"] == data["firstname"], "PATCH изменил поле, которое не передавали"

    @allure.title("DELETE /booking/{id}: 201, затем GET → 404")
    def test_delete_booking(self, api, token):
        booking_id = api.create(new_booking()).json()["bookingid"]
        assert api.delete(booking_id, token).status_code == 201
        assert api.get(booking_id).status_code == 404


@allure.epic("API бронирований")
@allure.feature("Безопасность и негативные сценарии")
class TestBookingNegative:
    @allure.title("Изменение без токена: {method} → 403")
    @pytest.mark.parametrize("method", ["PUT", "PATCH", "DELETE"])
    def test_modify_without_token(self, api, booking, method):
        booking_id, data = booking
        calls = {
            "PUT": lambda: api.update(booking_id, data),
            "PATCH": lambda: api.patch(booking_id, {"totalprice": 1}),
            "DELETE": lambda: api.delete(booking_id),
        }
        resp = calls[method]()
        assert resp.status_code == 403, f"Ожидали 403, получили {resp.status_code}"

    @allure.title("Авторизация с неверным паролем не выдаёт токен")
    def test_auth_bad_credentials(self, api):
        resp = api._request("POST", "/auth", json={"username": "admin", "password": "wrong"})
        assert "token" not in resp.json(), f"Токен выдан с неверным паролем: {resp.json()}"

    @allure.title("GET несуществующего бронирования → 404")
    def test_get_not_found(self, api):
        assert api.get(999999999).status_code == 404
