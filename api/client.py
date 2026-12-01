"""HTTP-клиенты API: каждый запрос и ответ прикладывается к шагу Allure."""
import json

import allure
import requests

from config import API_BASE_URL


class BaseClient:
    def __init__(self, base_url: str, headers: dict | None = None):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({"Accept": "application/json", **(headers or {})})

    def _request(self, method: str, path: str, **kwargs) -> requests.Response:
        kwargs.setdefault("timeout", 30)
        with allure.step(f"{method} {path}"):
            resp = self.session.request(method, f"{self.base_url}{path}", **kwargs)
            body = kwargs.get("json")
            if body is not None:
                allure.attach(json.dumps(body, ensure_ascii=False, indent=2), "Запрос", allure.attachment_type.JSON)
            if kwargs.get("headers"):
                headers = json.dumps(kwargs["headers"], ensure_ascii=False)
                allure.attach(headers, "Заголовки", allure.attachment_type.JSON)
            allure.attach(f"{resp.status_code}\n{resp.text}", "Ответ", allure.attachment_type.TEXT)
            return resp


class BookingClient(BaseClient):
    """Публичный учебный стенд restful-booker."""

    def __init__(self, base_url: str = API_BASE_URL):
        super().__init__(base_url)

    def auth(self, username: str = "admin", password: str = "password123") -> str:
        token = self._request("POST", "/auth", json={"username": username, "password": password}).json()["token"]
        return token

    def create(self, booking: dict) -> requests.Response:
        return self._request("POST", "/booking", json=booking)

    def get(self, booking_id: int) -> requests.Response:
        return self._request("GET", f"/booking/{booking_id}")

    def update(self, booking_id: int, booking: dict, token: str | None = None) -> requests.Response:
        return self._request("PUT", f"/booking/{booking_id}", json=booking, cookies=self._cookies(token))

    def patch(self, booking_id: int, fields: dict, token: str | None = None) -> requests.Response:
        return self._request("PATCH", f"/booking/{booking_id}", json=fields, cookies=self._cookies(token))

    def delete(self, booking_id: int, token: str | None = None) -> requests.Response:
        return self._request("DELETE", f"/booking/{booking_id}", cookies=self._cookies(token))

    @staticmethod
    def _cookies(token: str | None) -> dict:
        return {"token": token} if token else {}
