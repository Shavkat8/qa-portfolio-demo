import uuid

from api.client import BaseClient
from config import API_KEY


class PaymentsClient(BaseClient):
    def __init__(self, base_url):
        super().__init__(base_url)
        self.session.headers["X-API-Key"] = API_KEY

    def create_account(self, owner, currency="RUB", balance="1000.00"):
        return self.request("POST", "/api/v1/accounts", json={"owner": owner, "currency": currency, "balance": balance})

    def get_account(self, account_id, **kwargs):
        return self.request("GET", f"/api/v1/accounts/{account_id}", **kwargs)

    def transfer(self, from_id, to_id, amount, key=None):
        body = {"from_account_id": from_id, "to_account_id": to_id, "amount": amount}
        headers = {"Idempotency-Key": key or uuid.uuid4().hex}
        return self.request("POST", "/api/v1/transfers", json=body, headers=headers)
