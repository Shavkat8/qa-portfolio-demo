"""Проверки в БД: тест смотрит, что действие через API действительно записало данные. SQL и результат — в Allure."""
from decimal import Decimal

import allure
from sqlalchemy import create_engine, text


class Db:
    def __init__(self, url: str):
        self.engine = create_engine(url)

    def query(self, sql: str, **params) -> list[dict]:
        with allure.step(f"SQL: {sql}"), self.engine.connect() as c:
            rows = [dict(r._mapping) for r in c.execute(text(sql), params)]
            allure.attach(f"{sql}\nparams={params}\n\n{rows}", "SQL", allure.attachment_type.TEXT)
            return rows

    def balance(self, account_id: int) -> Decimal:
        return Decimal(str(self.query("SELECT balance FROM accounts WHERE id = :id", id=account_id)[0]["balance"]))

    def transfers_by_key(self, key: str) -> list[dict]:
        return self.query("SELECT * FROM transfers WHERE idempotency_key = :k", k=key)
