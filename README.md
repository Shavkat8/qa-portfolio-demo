# Автотесты на Python

[![tests](https://github.com/Shavkat8/qa-portfolio-demo/actions/workflows/tests.yml/badge.svg)](https://github.com/Shavkat8/qa-portfolio-demo/actions/workflows/tests.yml)

Учебный проект: UI, мобильная версия, API с проверкой в базе и немного нагрузки.

- [Отчёт Allure](https://shavkat8.github.io/qa-portfolio-demo/)
- [Отчёт Locust](https://shavkat8.github.io/qa-portfolio-demo/load-report.html)

## Что тестируется

- [saucedemo.com](https://www.saucedemo.com): вход, каталог, корзина, заказ, мобильная версия
- [restful-booker](https://restful-booker.herokuapp.com/apidoc/): бронирования через API
- Payments API из папки `app`: счета и переводы. После перевода баланс проверяется и в ответе, и в базе

В Payments API специально оставлен один баг, тест на него помечен `xfail`. [Описание бага](docs/bug-reports.md), [тест-кейсы](docs/test-cases.md), [тест-план](docs/test-plan.md).

## Запуск

```bash
poetry install
poetry run playwright install chromium
poetry run pytest -n 4
allure serve allure-results
```

Отдельно можно запустить `-m ui`, `-m mobile`, `-m api` или `-m service`. Браузер будет видно с `HEADLESS=0`.

Payments API для тестов запускается сам, на SQLite. С PostgreSQL:

```bash
docker compose up -d
export PAYMENTS_URL=http://localhost:8000
export DATABASE_URL=postgresql+psycopg://qa:qa@localhost:5432/payments
poetry run pytest -m service
```

Нагрузка:

```bash
poetry install --with load
poetry run locust -f load/locustfile.py --host http://localhost:8000 --headless -u 20 -r 5 -t 30s
```
