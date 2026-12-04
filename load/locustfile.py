import os
import uuid

from locust import HttpUser, between, events, task


class PaymentsUser(HttpUser):
    wait_time = between(0.1, 0.5)

    def on_start(self):
        self.client.headers["X-API-Key"] = os.getenv("API_KEY", "demo-key")
        self.sender = self.create_account("100000.00")
        self.receiver = self.create_account("0.00")

    def create_account(self, balance):
        body = {"owner": "Load", "currency": "RUB", "balance": balance}
        return self.client.post("/api/v1/accounts", json=body).json()["id"]

    @task(3)
    def transfer(self):
        body = {"from_account_id": self.sender, "to_account_id": self.receiver, "amount": "1.00"}
        self.client.post("/api/v1/transfers", json=body, headers={"Idempotency-Key": uuid.uuid4().hex})

    @task
    def balance(self):
        self.client.get(f"/api/v1/accounts/{self.sender}", name="/api/v1/accounts/{id}")


# если сервис не уложился в требования, CI должен упасть
@events.quitting.add_listener
def check_sla(environment, **kwargs):
    total = environment.stats.total
    p95 = total.get_response_time_percentile(0.95) or 0
    if total.fail_ratio > 0.01 or p95 > 500 or total.total_rps < 20:
        print(f"SLA нарушен: ошибки {total.fail_ratio:.1%}, p95 {p95} мс, RPS {total.total_rps:.0f}")
        environment.process_exit_code = 1
