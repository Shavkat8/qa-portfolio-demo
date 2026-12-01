"""Клиент Payments API (сервис из папки app/)."""
import uuid

import requests

from api.client import BaseClient
from config import PAYMENTS_API_KEY


class PaymentsClient(BaseClient):
    def __init__(self, base_url: str, api_key: str | None = PAYMENTS_API_KEY):
        super().__init__(base_url, {"X-API-Key": api_key} if api_key else {})

    def create_account(self, owner: str, currency: str = "RUB", balance: str = "1000.00") -> requests.Response:
        body = {"owner": owner, "currency": currency, "balance": balance}
        return self._request("POST", "/api/v1/accounts", json=body)

    def get_account(self, account_id: int) -> requests.Response:
        return self._request("GET", f"/api/v1/accounts/{account_id}")

    def transfer(self, from_id: int, to_id: int, amount, key: str | None = None) -> requests.Response:
        headers = {"Idempotency-Key": key or uuid.uuid4().hex}
        body = {"from_account_id": from_id, "to_account_id": to_id, "amount": amount}
        return self._request("POST", "/api/v1/transfers", json=body, headers=headers)

    def get_transfer(self, transfer_id: int) -> requests.Response:
        return self._request("GET", f"/api/v1/transfers/{transfer_id}")
