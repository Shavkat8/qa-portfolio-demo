# QA Automation Portfolio — UI, Mobile и API автотесты на Python

[![tests](https://github.com/Shavkat8/qa-portfolio-demo/actions/workflows/tests.yml/badge.svg)](https://github.com/Shavkat8/qa-portfolio-demo/actions/workflows/tests.yml)
[![Allure Report](https://img.shields.io/badge/Allure-отчёт-orange)](https://shavkat8.github.io/qa-portfolio-demo/)
![Python](https://img.shields.io/badge/Python-3.12-3776AB)
![Playwright](https://img.shields.io/badge/Playwright-1.51-2EAD33)
![Pytest](https://img.shields.io/badge/Pytest-8-0A9EDC)

Пример проекта автотестов, каким я сдаю его заказчику: структура, отчёты, CI и запуск одной командой.

**Живой отчёт Allure:** https://shavkat8.github.io/qa-portfolio-demo/ — обновляется после каждого прогона в CI.

## Что покрыто

| Слой | Объект | Проверки |
|---|---|---|
| UI | интернет-магазин [saucedemo.com](https://www.saucedemo.com) | вход, заблокированный пользователь, негативные сценарии входа, сортировка, корзина, E2E-оформление заказа |
| Mobile | мобильная версия (эмуляция iPhone 13, Pixel 5) | вход и каталог, отсутствие горизонтальной прокрутки, корзина |
| API | REST API [restful-booker](https://restful-booker.herokuapp.com/apidoc/) | CRUD, контракт ответа (pydantic), авторизация, 403 без токена, 404 |

23 теста, параллельный прогон в 4 потока — около 35 секунд.

## Стек

Python 3.12 · Poetry · Pytest · Playwright · Requests · Pydantic · Allure · pytest-xdist · GitHub Actions · Ruff

## Подходы

- **Page Object** — локаторы и действия страниц в `pages/`, тесты читаются как сценарий.
- **Стабильные локаторы** — `get_by_role`, `get_by_placeholder`, `get_by_test_id`; без `sleep`, только ожидания Playwright.
- **API-клиент** — каждый запрос и ответ прикладывается к шагу Allure, падение разбирается без перезапуска.
- **Контрактные проверки** — схемы pydantic в строгом режиме: лишнее поле или неверный тип ломают тест.
- **Изоляция данных** — тест создаёт своё бронирование и удаляет его в teardown фикстуры; тесты независимы и идут параллельно.
- **Параметризация** — негативные сценарии и устройства без копирования кода.
- **Отчёт** — шаги на русском, severity, скриншот каждого теста, видео упавших, окружение прогона.
- **CI** — линтер → тесты → отчёт Allure с историей на GitHub Pages; ежедневный прогон по расписанию.

## Структура

```
api/            клиент API и схемы ответов (pydantic)
data/           тестовые пользователи и генераторы данных
pages/          Page Object страниц магазина
tests/ui        UI-тесты, мобильная эмуляция
tests/api       API-тесты
config.py       URL и параметры прогона из переменных окружения
conftest.py     фикстуры: браузер, устройства, API-клиент, данные с teardown
```

## Запуск

```bash
poetry install
poetry run playwright install chromium

poetry run pytest -n 4                 # все тесты
poetry run pytest -m api               # только API
poetry run pytest -m mobile            # только мобильная версия
HEADLESS=0 poetry run pytest -m ui     # UI с открытым браузером

allure serve allure-results            # открыть отчёт
```

## Скриншоты отчёта

![Сводка](portfolio/1_overview.png)
![Шаги теста](portfolio/3_test_steps.png)
