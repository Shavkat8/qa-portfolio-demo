import allure
import pytest

from api.schemas.booking import Booking, CreatedBooking
from data.bookings import new_booking

# стенд чужой и иногда отвечает 503, поэтому перезапуск
pytestmark = [pytest.mark.api, pytest.mark.flaky(reruns=2, reruns_delay=3)]


@allure.feature("Бронирования")
class TestBooking:
    @allure.title("Создание")
    def test_create(self, api, token):
        data = new_booking()
        resp = api.create(data)
        assert resp.status_code == 200
        created = CreatedBooking.model_validate(resp.json())
        assert created.booking.model_dump() == data
        api.delete(created.bookingid, token)

    @allure.title("Получение по id")
    def test_get(self, api, booking):
        resp = api.get(booking["bookingid"])
        assert resp.status_code == 200
        Booking.model_validate(resp.json())
        assert resp.json() == booking["booking"]

    @allure.title("Полное обновление")
    def test_update(self, api, token, booking):
        data = new_booking(firstname="Updated", depositpaid=False)
        resp = api.update(booking["bookingid"], data, token)
        assert resp.status_code == 200
        assert resp.json() == data

    @allure.title("Обновление только цены")
    def test_patch(self, api, token, booking):
        resp = api.patch(booking["bookingid"], {"totalprice": 999}, token)
        assert resp.status_code == 200
        assert resp.json() == {**booking["booking"], "totalprice": 999}

    @allure.title("Удаление")
    def test_delete(self, api, token):
        booking_id = api.create(new_booking()).json()["bookingid"]
        assert api.delete(booking_id, token).status_code == 201
        assert api.get(booking_id).status_code == 404

    @allure.title("{method} без токена")
    @pytest.mark.parametrize("method", ["PUT", "PATCH", "DELETE"])
    def test_without_token(self, api, booking, method):
        resp = api.request(method, f"/booking/{booking['bookingid']}", json=booking["booking"])
        assert resp.status_code == 403

    @allure.title("Неверный пароль")
    def test_wrong_password(self, api):
        assert "token" not in api.auth(password="wrong").json()

    @allure.title("Несуществующее бронирование")
    def test_not_found(self, api):
        assert api.get(999999999).status_code == 404
