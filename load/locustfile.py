"""Нагрузка на Payments API: создание счетов, переводы, чтение баланса.

Запуск (сервис уже поднят, например `poetry run uvicorn app.main:app`):
    poetry run locust -f load/locustfile.py --host http://127.0.0.1:8000 --headless \\
        -u 20 -r 5 -t 30s --html load-report.html

Критерии (SLA) проверяются в конце прогона — при нарушении locust завершается с кодом 1, и CI падает:
    ошибки < 1 %, p95 < 500 мс, RPS > 20.
"""
import os
import uuid

from locust import HttpUser, between, events, task

API_KEY = os.getenv("API_KEY", "demo-key")
SLA_FAIL_RATIO = 0.01
SLA_P95_MS = int(os.getenv("SLA_P95_MS", "500"))
SLA_MIN_RPS = float(os.getenv("SLA_MIN_RPS", "20"))


class PaymentsUser(HttpUser):
    wait_time = between(0.1, 0.5)

    def on_start(self):
        self.client.headers.update({"X-API-Key": API_KEY})
        self.src = self._account("100000.00")
        self.dst = self._account("0.00")

    def _account(self, balance: str) -> int:
        body = {"owner": f"Load {uuid.uuid4().hex[:8]}", "currency": "RUB", "balance": balance}
        return self.client.post("/api/v1/accounts", json=body, name="POST /accounts").json()["id"]

    @task(3)
    def transfer(self):
        with self.client.post("/api/v1/transfers", name="POST /transfers",
                              json={"from_account_id": self.src, "to_account_id": self.dst, "amount": "1.00"},
                              headers={"Idempotency-Key": uuid.uuid4().hex}, catch_response=True) as r:
            if r.status_code != 201:
                r.failure(f"{r.status_code}: {r.text[:100]}")

    @task(1)
    def balance(self):
        self.client.get(f"/api/v1/accounts/{self.src}", name="GET /accounts/{id}")


@events.quitting.add_listener
def check_sla(environment, **_):
    total = environment.stats.total
    p95 = total.get_response_time_percentile(0.95) or 0
    problems = []
    if total.fail_ratio > SLA_FAIL_RATIO:
        problems.append(f"ошибки {total.fail_ratio:.2%} > {SLA_FAIL_RATIO:.0%}")
    if p95 > SLA_P95_MS:
        problems.append(f"p95 {p95:.0f} мс > {SLA_P95_MS} мс")
    if total.total_rps < SLA_MIN_RPS:
        problems.append(f"RPS {total.total_rps:.1f} < {SLA_MIN_RPS}")
    print(f"SLA: запросов {total.num_requests}, ошибок {total.fail_ratio:.2%}, "
          f"p95 {p95:.0f} мс, RPS {total.total_rps:.1f}")
    if problems:
        print("SLA нарушен: " + "; ".join(problems))
        environment.process_exit_code = 1
