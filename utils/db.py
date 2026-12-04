from decimal import Decimal

import allure
from sqlalchemy import create_engine, text


class Db:
    def __init__(self, url):
        self.engine = create_engine(url)

    def query(self, sql, **params):
        with allure.step(f"SQL: {sql}"), self.engine.connect() as conn:
            rows = [dict(row) for row in conn.execute(text(sql), params).mappings()]
            allure.attach(str(rows), "Результат", allure.attachment_type.TEXT)
            return rows

    def balance(self, account_id):
        rows = self.query("SELECT balance FROM accounts WHERE id = :id", id=account_id)
        return Decimal(str(rows[0]["balance"]))
