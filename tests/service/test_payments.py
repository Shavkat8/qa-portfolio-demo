import uuid
from decimal import Decimal

import allure
import pytest

from api.schemas.payments import Account, Transfer

pytestmark = pytest.mark.service


@allure.feature("Счета")
class TestAccounts:
    @allure.title("TC-PAY-01: создание счёта")
    def test_pay_01_create_account(self, payments, db):
        resp = payments.create_account("Autotest", "USD", "250.50")
        assert resp.status_code == 201
        account = Account.model_validate(resp.json())
        assert account.currency == "USD"
        assert account.balance == "250.50"
        assert db.balance(account.id) == Decimal("250.50")

    @allure.title("TC-PAY-02: несуществующий счёт")
    def test_pay_02_account_not_found(self, payments):
        assert payments.get_account(10**9).status_code == 404

    @allure.title("TC-PAY-03: запрос без ключа")
    def test_pay_03_no_api_key(self, payments, new_account):
        resp = payments.get_account(new_account(), headers={"X-API-Key": ""})
        assert resp.status_code == 401


@allure.feature("Переводы")
class TestTransfers:
    @allure.title("TC-PAY-04: перевод")
    def test_pay_04_transfer(self, payments, db, new_account):
        sender, receiver = new_account(balance="1000.00"), new_account(balance="0.00")
        resp = payments.transfer(sender, receiver, "250.75")
        assert resp.status_code == 201
        transfer = Transfer.model_validate(resp.json())
        assert payments.get_account(sender).json()["balance"] == "749.25"
        assert payments.get_account(receiver).json()["balance"] == "250.75"
        assert db.balance(sender) == Decimal("749.25")
        assert db.balance(receiver) == Decimal("250.75")
        assert db.query("SELECT status FROM transfers WHERE id = :id", id=transfer.id) == [{"status": "completed"}]

    @allure.title("TC-PAY-05: повтор запроса не списывает деньги второй раз")
    def test_pay_05_idempotency(self, payments, db, new_account):
        sender, receiver = new_account(balance="500.00"), new_account()
        key = uuid.uuid4().hex
        first = payments.transfer(sender, receiver, "100.00", key)
        second = payments.transfer(sender, receiver, "100.00", key)
        assert first.status_code == 201
        assert first.json()["id"] == second.json()["id"]
        assert len(db.query("SELECT id FROM transfers WHERE idempotency_key = :key", key=key)) == 1
        assert db.balance(sender) == Decimal("400.00")

    @allure.title("TC-PAY-06: не хватает денег")
    def test_pay_06_insufficient_funds(self, payments, db, new_account):
        sender, receiver = new_account(balance="50.00"), new_account(balance="10.00")
        resp = payments.transfer(sender, receiver, "50.01")
        assert resp.status_code == 409
        assert resp.json()["detail"] == "insufficient funds"
        assert db.balance(sender) == Decimal("50.00")
        assert db.balance(receiver) == Decimal("10.00")

    @allure.title("TC-PAY-07: счета в разных валютах")
    def test_pay_07_different_currency(self, payments, db, new_account):
        sender, receiver = new_account("RUB"), new_account("USD")
        assert payments.transfer(sender, receiver, "10.00").status_code == 422
        assert db.balance(sender) == Decimal("1000.00")

    @allure.title("TC-PAY-08: сумма {amount}")
    @pytest.mark.parametrize("amount", ["0", "-1.00", "10.001", "abc", None])
    def test_pay_08_invalid_amount(self, payments, new_account, amount):
        assert payments.transfer(new_account(), new_account(), amount).status_code == 422

    @allure.title("TC-PAY-09: перевод с несуществующего счёта")
    def test_pay_09_unknown_account(self, payments, new_account):
        assert payments.transfer(10**9, new_account(), "1.00").status_code == 404

    @allure.title("TC-PAY-10: нет Idempotency-Key")
    def test_pay_10_no_idempotency_key(self, payments, new_account):
        body = {"from_account_id": new_account(), "to_account_id": new_account(), "amount": "1.00"}
        assert payments.request("POST", "/api/v1/transfers", json=body).status_code == 422

    @allure.title("TC-PAY-11: перевод на тот же счёт")
    @pytest.mark.xfail(reason="BUG-PAY-001", strict=True)
    def test_pay_11_same_account(self, payments, new_account):
        account = new_account()
        assert payments.transfer(account, account, "10.00").status_code == 422
