# Тест-кейсы: Payments API

Все запросы — с заголовком `X-API-Key: demo-key`, если не указано иное. Автотест — `tests/service/test_payments.py`, ID кейса есть в имени теста и в заголовке Allure.

| ID | Название | Предусловия | Шаги | Ожидаемый результат | Автотест |
|---|---|---|---|---|---|
| TC-PAY-01 | Создание счёта | — | `POST /api/v1/accounts` `{owner, currency: USD, balance: 250.50}` | 201; ответ по схеме `Account`; в `accounts` одна строка с тем же владельцем и балансом 250.50 | `test_pay_01_create_account` |
| TC-PAY-02 | Несуществующий счёт | — | `GET /api/v1/accounts/1000000000` | 404, тело `{detail}` | `test_pay_02_account_not_found` |
| TC-PAY-03 | Запрос без ключа | есть счёт | `GET /api/v1/accounts/{id}` с пустым `X-API-Key` | 401 | `test_pay_03_no_api_key` |
| TC-PAY-04 | Успешный перевод | счёт A = 1000.00, счёт B = 0.00, валюта RUB | `POST /api/v1/transfers` A→B 250.75 | 201; A = 749.25, B = 250.75 в API и в БД; перевод в `transfers` со статусом `completed` | `test_pay_04_transfer_success` |
| TC-PAY-05 | Идемпотентность | A = 500.00 | 2 раза `POST /transfers` A→B 100.00 с одним `Idempotency-Key` | оба ответа с одним `id`; в БД один перевод с этим ключом; A = 400.00 | `test_pay_05_idempotency` |
| TC-PAY-06 | Недостаточно средств | A = 50.00, B = 10.00 | `POST /transfers` A→B 50.01 | 409 `insufficient funds`; балансы в БД не изменились | `test_pay_06_insufficient_funds` |
| TC-PAY-07 | Разные валюты | A в RUB, B в USD | `POST /transfers` A→B 10.00 | 422; баланс A в БД не изменился | `test_pay_07_currency_mismatch` |
| TC-PAY-08 | Некорректная сумма | A, B | `POST /transfers` с суммой `0`, `-1.00`, `10.001`, `abc`, `null` | 422 на каждое значение | `test_pay_08_invalid_amount` (5 параметров) |
| TC-PAY-09 | Счёт списания не существует | B | `POST /transfers` 1000000000→B | 404 | `test_pay_09_unknown_account` |
| TC-PAY-10 | Нет `Idempotency-Key` | A, B | `POST /transfers` без заголовка | 422 | `test_pay_10_no_idempotency_key` |
| TC-PAY-11 | Перевод на тот же счёт | A | `POST /transfers` A→A 10.00 | 422 — перевод запрещён | `test_pay_11_same_account` — **xfail, [BUG-PAY-001](bug-reports.md#bug-pay-001)** |

## Нагрузка
| ID | Сценарий | Профиль | Критерии | Где |
|---|---|---|---|---|
| LT-PAY-01 | Переводы и чтение баланса | 20 пользователей, разгон 5/с, 30 с, переводы : чтение = 3 : 1 | ошибки < 1 %, p95 < 500 мс, RPS ≥ 20 | `load/locustfile.py`, отчёт в CI |
