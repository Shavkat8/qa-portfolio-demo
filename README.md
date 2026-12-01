# QA Automation Portfolio — UI, Mobile, API, БД и нагрузка на Python

[![tests](https://github.com/Shavkat8/qa-portfolio-demo/actions/workflows/tests.yml/badge.svg)](https://github.com/Shavkat8/qa-portfolio-demo/actions/workflows/tests.yml)
[![Allure Report](https://img.shields.io/badge/Allure-отчёт-orange)](https://shavkat8.github.io/qa-portfolio-demo/)
[![Load Report](https://img.shields.io/badge/Locust-нагрузка-green)](https://shavkat8.github.io/qa-portfolio-demo/load-report.html)
![Python](https://img.shields.io/badge/Python-3.12-3776AB)
![Playwright](https://img.shields.io/badge/Playwright-1.51-2EAD33)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1)

Проект автотестов в том виде, в каком я веду его на работе и сдаю заказчику: свой тестируемый сервис, проверки в БД, нагрузка, тестовая документация, CI и отчёт.

| | |
|---|---|
| **Отчёт Allure** | https://shavkat8.github.io/qa-portfolio-demo/ — обновляется после каждого прогона |
| **Отчёт нагрузки** | https://shavkat8.github.io/qa-portfolio-demo/load-report.html |
| **Тестов** | 38 (37 passed + 1 xfail по известному багу), параллельно в 4 потока ≈ 40 с |
| **Нагрузка** | 20 пользователей, 30 с, PostgreSQL в CI: 1840 запросов, ошибки 0 %, p95 ≈ 60 мс, ≈ 62 RPS (SLA — < 1 % и < 500 мс) |
| **Документация** | [тест-план](docs/test-plan.md) · [тест-кейсы](docs/test-cases.md) · [баг-репорты](docs/bug-reports.md) |

## Что покрыто

| Слой | Объект | Проверки |
|---|---|---|
| **Payments API + БД** | собственный сервис переводов [`app/`](app/main.py) (FastAPI, SQLAlchemy, PostgreSQL) | счета и переводы, балансы в API и в БД, идемпотентность `Idempotency-Key`, нехватка средств, разные валюты, граничные суммы, авторизация, известный баг в xfail |
| **Нагрузка** | тот же сервис, [Locust](load/locustfile.py) | переводы и чтение баланса 3 : 1, SLA проверяется автоматически — при нарушении CI падает |
| **UI** | интернет-магазин [saucedemo.com](https://www.saucedemo.com) | вход, заблокированный пользователь, негативные сценарии, сортировка, корзина, E2E-оформление заказа |
| **Mobile** | мобильная версия (эмуляция iPhone 13, Pixel 5) | вход и каталог, отсутствие горизонтальной прокрутки, корзина |
| **API (внешний стенд)** | REST API [restful-booker](https://restful-booker.herokuapp.com/apidoc/) | CRUD, контракт ответа, 403 без токена, 404 |

## Как устроен фреймворк и почему

- **Свой сервис, а не только учебные стенды.** Payments API поднимается вместе с PostgreSQL — так можно проверить не только ответ API, но и то, что записалось в базу, и держать известный дефект под контролем.
- **Проверка в БД после каждого действия.** `utils/db.py` выполняет SQL и прикладывает запрос и результат к шагу Allure. Ответ 201 — ещё не успех: перевод считается проверенным, когда балансы совпали в API и в таблицах.
- **Деньги — граничные и негативные сценарии в первую очередь.** Двойное списание при повторе запроса, частичное изменение балансов при ошибке, суммы `0`, `-1.00`, `10.001` — именно здесь ломаются платёжные системы.
- **Изоляция данных.** Каждый тест создаёт свои счета через фабрику `new_account`, бронирования удаляются в teardown — тесты не зависят друг от друга и идут параллельно.
- **Контракт.** Схемы pydantic в строгом режиме: лишнее поле, неверный тип или сумма не в формате `0.00` ломают тест.
- **Один код — разные окружения.** Без Docker фикстура сама поднимает сервис на SQLite (своя база на каждый поток xdist); с Docker и в CI тесты идут против PostgreSQL — достаточно задать `PAYMENTS_URL` и `DATABASE_URL`.
- **Page Object и стабильные локаторы** для UI: `get_by_role`, `get_by_placeholder`, `get_by_test_id`; без `sleep`, только ожидания Playwright.
- **Отчёт для разбора без перезапуска:** запросы, ответы, заголовки и SQL в шагах, скриншот каждого UI-теста, видео упавших, окружение прогона, ID тест-кейса в заголовке.

### Нестабильные тесты и известные баги

- **Известный дефект** ([BUG-PAY-001](docs/bug-reports.md#bug-pay-001)) — тест остаётся в наборе как `xfail(strict=True)` со ссылкой на баг-репорт. Отчёт остаётся зелёным, баг виден. Когда баг исправят, тест станет XPASS и упадёт — сигнал снять пометку.
- **Внешний стенд** restful-booker иногда отвечает 503 на «холодном старте» — для него 2 перезапуска с паузой (`pytest-rerunfailures`), каждый перезапуск виден в Allure.
- **В своём сервисе перезапусков нет:** если тест там плавает, это дефект, а не повод для retry.

## Стек

Python 3.12 · Poetry · Pytest · pytest-xdist · Playwright · Requests · Pydantic · FastAPI · SQLAlchemy · PostgreSQL · Locust · Allure · Docker Compose · GitHub Actions · GitLab CI · Ruff

## Структура

```
app/                 тестируемый сервис Payments API (FastAPI + SQLAlchemy)
api/                 HTTP-клиенты (Allure-шаги на каждый запрос) и схемы ответов pydantic
utils/db.py          проверки в БД с прикреплением SQL к отчёту
data/                тестовые пользователи и генераторы данных
pages/               Page Object страниц магазина
tests/service        Payments API: API + БД (TC-PAY-01…11)
tests/api            внешний стенд restful-booker
tests/ui             UI-тесты и мобильная эмуляция
load/locustfile.py   нагрузка и автоматическая проверка SLA
docs/                тест-план, тест-кейсы, баг-репорты
conftest.py          фикстуры: браузер, устройства, сервис, БД, данные с teardown
.github/workflows    CI GitHub Actions (PostgreSQL service, тесты, нагрузка, Allure → Pages)
.gitlab-ci.yml       тот же пайплайн для GitLab CI
```

## Запуск

```bash
poetry install --with load
poetry run playwright install chromium

poetry run pytest -n 4                 # все тесты (Payments API поднимется сам на SQLite)
poetry run pytest -m service           # Payments API + БД
poetry run pytest -m api               # внешний стенд restful-booker
poetry run pytest -m "ui or mobile"    # UI и мобильная версия
HEADLESS=0 poetry run pytest -m ui     # UI с открытым браузером

allure serve allure-results            # открыть отчёт
```

С PostgreSQL в Docker — как в CI:

```bash
docker compose up -d
export PAYMENTS_URL=http://localhost:8000 DATABASE_URL=postgresql+psycopg://qa:qa@localhost:5432/payments
poetry run pytest -m service -n 4
poetry run locust -f load/locustfile.py --host $PAYMENTS_URL --headless -u 20 -r 5 -t 30s --html load-report.html
```

Документация API сервиса после запуска — http://localhost:8000/docs (Swagger).

## CI

Линтер → PostgreSQL и Payments API в service-контейнере → все тесты в 4 потока → нагрузка с проверкой SLA → отчёт Allure с историей и отчёт Locust на GitHub Pages. Прогон на каждый push, pull request и ежедневно по расписанию. При падении — видео упавших тестов и лог сервиса в артефактах. Тот же пайплайн для GitLab — в [`.gitlab-ci.yml`](.gitlab-ci.yml).

## Скриншоты отчётов

Сводка Allure: 38 тестов, тренд прогонов, окружение

![Сводка](portfolio/1_overview.png)

Тест Payments API: запросы к API и SQL-проверки балансов в шагах

![Шаги теста с проверкой в БД](portfolio/3_test_steps.png)

Отчёт нагрузки Locust из CI

![Нагрузка](portfolio/4_load_report.png)
