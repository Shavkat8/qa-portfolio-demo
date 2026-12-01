"""Payments API: бизнес-правила переводов с проверкой данных в БД.

Тест-кейсы: docs/test-cases.md (TC-PAY-xx) — ID в названии каждого теста.
"""
import uuid
from decimal import Decimal

import allure
import pytest

from api.schemas.payments import Account, Error, Transfer

BUGS_URL = "https://github.com/Shavkat8/qa-portfolio-demo/blob/main/docs/bug-reports.md"

pytestmark = pytest.mark.service


@allure.epic("Payments API")
@allure.feature("Счета")
class TestAccounts:
    @allure.title("TC-PAY-01: создание счёта — 201, контракт и запись в БД")
    @allure.severity(allure.severity_level.BLOCKER)
    def test_pay_01_create_account(self, payments, payments_db):
        resp = payments.create_account(f"Autotest {uuid.uuid4().hex[:8]}", "USD", "250.50")
        assert resp.status_code == 201, f"Код ответа: {resp.status_code}"
        acc = Account.model_validate(resp.json())
        assert (acc.currency, acc.balance) == ("USD", "250.50"), acc
        row = payments_db.query("SELECT owner, currency, balance FROM accounts WHERE id = :id", id=acc.id)
        assert len(row) == 1, f"Счёт {acc.id} не найден в БД"
        assert row[0]["owner"] == acc.owner and Decimal(str(row[0]["balance"])) == Decimal("250.50"), row

    @allure.title("TC-PAY-02: несуществующий счёт — 404")
    def test_pay_02_account_not_found(self, payments):
        resp = payments.get_account(10**9)
        assert resp.status_code == 404, f"Код ответа: {resp.status_code}"
        Error.model_validate(resp.json())

    @allure.title("TC-PAY-03: запрос без X-API-Key — 401")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_pay_03_no_api_key(self, payments, new_account):
        acc = new_account()
        resp = payments.session.get(f"{payments.base_url}/api/v1/accounts/{acc['id']}", headers={"X-API-Key": ""})
        assert resp.status_code == 401, f"Код ответа: {resp.status_code}"


@allure.epic("Payments API")
@allure.feature("Переводы")
class TestTransfers:
    @allure.title("TC-PAY-04: перевод списывает и зачисляет сумму — в API и в БД")
    @allure.severity(allure.severity_level.BLOCKER)
    def test_pay_04_transfer_success(self, payments, payments_db, new_account):
        src, dst = new_account(balance="1000.00"), new_account(balance="0.00")
        resp = payments.transfer(src["id"], dst["id"], "250.75")
        assert resp.status_code == 201, f"Код ответа: {resp.status_code}"
        t = Transfer.model_validate(resp.json())
        assert t.amount == "250.75", t
        with allure.step("Балансы в API"):
            assert payments.get_account(src["id"]).json()["balance"] == "749.25"
            assert payments.get_account(dst["id"]).json()["balance"] == "250.75"
        with allure.step("Балансы и перевод в БД"):
            assert payments_db.balance(src["id"]) == Decimal("749.25")
            assert payments_db.balance(dst["id"]) == Decimal("250.75")
            rows = payments_db.query("SELECT status FROM transfers WHERE id = :id", id=t.id)
            assert rows == [{"status": "completed"}], rows

    @allure.title("TC-PAY-05: повтор с тем же Idempotency-Key не списывает второй раз")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_pay_05_idempotency(self, payments, payments_db, new_account):
        src, dst = new_account(balance="500.00"), new_account()
        key = uuid.uuid4().hex
        first = payments.transfer(src["id"], dst["id"], "100.00", key=key)
        second = payments.transfer(src["id"], dst["id"], "100.00", key=key)
        assert first.status_code == 201, f"Первый запрос: {first.status_code}"
        assert second.status_code in (200, 201), f"Повтор: {second.status_code}"
        assert second.json()["id"] == first.json()["id"], "Повтор создал новый перевод"
        assert len(payments_db.transfers_by_key(key)) == 1, "В БД больше одного перевода с одним ключом"
        assert payments_db.balance(src["id"]) == Decimal("400.00"), "Сумма списана дважды"

    @allure.title("TC-PAY-06: недостаточно средств — 409, балансы не изменились")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_pay_06_insufficient_funds(self, payments, payments_db, new_account):
        src, dst = new_account(balance="50.00"), new_account(balance="10.00")
        resp = payments.transfer(src["id"], dst["id"], "50.01")
        assert resp.status_code == 409, f"Код ответа: {resp.status_code}"
        assert Error.model_validate(resp.json()).detail == "insufficient funds"
        assert (payments_db.balance(src["id"]), payments_db.balance(dst["id"])) == (Decimal("50.00"), Decimal("10.00"))

    @allure.title("TC-PAY-07: разные валюты счетов — 422")
    def test_pay_07_currency_mismatch(self, payments, payments_db, new_account):
        src, dst = new_account("RUB"), new_account("USD")
        resp = payments.transfer(src["id"], dst["id"], "10.00")
        assert resp.status_code == 422, f"Код ответа: {resp.status_code}"
        assert payments_db.balance(src["id"]) == Decimal("1000.00"), "Деньги списались при ошибке валюты"

    @allure.title("TC-PAY-08: некорректная сумма {amount!r} — 422")
    @pytest.mark.parametrize("amount", ["0", "-1.00", "10.001", "abc", None])
    def test_pay_08_invalid_amount(self, payments, new_account, amount):
        src, dst = new_account(), new_account()
        resp = payments.transfer(src["id"], dst["id"], amount)
        assert resp.status_code == 422, f"Сумма {amount!r}: код {resp.status_code}"

    @allure.title("TC-PAY-09: перевод с несуществующего счёта — 404")
    def test_pay_09_unknown_account(self, payments, new_account):
        dst = new_account()
        resp = payments.transfer(10**9, dst["id"], "1.00")
        assert resp.status_code == 404, f"Код ответа: {resp.status_code}"

    @allure.title("TC-PAY-10: без Idempotency-Key — 422")
    def test_pay_10_no_idempotency_key(self, payments, new_account):
        src, dst = new_account(), new_account()
        body = {"from_account_id": src["id"], "to_account_id": dst["id"], "amount": "1.00"}
        resp = payments.session.post(f"{payments.base_url}/api/v1/transfers", json=body, timeout=10)
        assert resp.status_code == 422, f"Код ответа: {resp.status_code}"

    @allure.title("TC-PAY-11: перевод на тот же счёт запрещён — 422")
    @allure.issue(f"{BUGS_URL}#bug-pay-001", "BUG-PAY-001")
    @pytest.mark.xfail(reason="BUG-PAY-001: перевод на тот же счёт проходит с кодом 201", strict=True)
    def test_pay_11_same_account(self, payments, new_account):
        acc = new_account()
        resp = payments.transfer(acc["id"], acc["id"], "10.00")
        assert resp.status_code == 422, f"Код ответа: {resp.status_code}"
