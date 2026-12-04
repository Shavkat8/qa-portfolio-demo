import json

import allure
import requests

from config import API_BASE_URL


class BaseClient:
    def __init__(self, base_url):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers["Accept"] = "application/json"

    def request(self, method, path, **kwargs):
        with allure.step(f"{method} {path}"):
            resp = self.session.request(method, self.base_url + path, timeout=30, **kwargs)
            if "json" in kwargs:
                body = json.dumps(kwargs["json"], ensure_ascii=False, indent=2)
                allure.attach(body, "Запрос", allure.attachment_type.JSON)
            allure.attach(f"{resp.status_code}\n{resp.text}", "Ответ", allure.attachment_type.TEXT)
            return resp


class BookingClient(BaseClient):
    def __init__(self):
        super().__init__(API_BASE_URL)

    def auth(self, username="admin", password="password123"):
        return self.request("POST", "/auth", json={"username": username, "password": password})

    def create(self, booking):
        return self.request("POST", "/booking", json=booking)

    def get(self, booking_id):
        return self.request("GET", f"/booking/{booking_id}")

    def update(self, booking_id, booking, token):
        return self.request("PUT", f"/booking/{booking_id}", json=booking, cookies={"token": token})

    def patch(self, booking_id, fields, token):
        return self.request("PATCH", f"/booking/{booking_id}", json=fields, cookies={"token": token})

    def delete(self, booking_id, token):
        return self.request("DELETE", f"/booking/{booking_id}", cookies={"token": token})
