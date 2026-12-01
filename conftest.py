import os
import platform
import socket
import subprocess
import sys
import time
import uuid
from pathlib import Path

import allure
import pytest
import requests
from playwright.sync_api import sync_playwright

import config
from api.client import BookingClient
from api.payments_client import PaymentsClient
from data.bookings import new_booking
from utils.db import Db


@pytest.fixture(scope="session")
def playwright_instance():
    with sync_playwright() as p:
        p.selectors.set_test_id_attribute("data-test")  # saucedemo размечает элементы атрибутом data-test
        yield p


@pytest.fixture(scope="session")
def browser(playwright_instance):
    b = playwright_instance.chromium.launch(headless=config.HEADLESS)
    yield b
    b.close()


def _page(browser, request, **context_args):
    ctx = browser.new_context(record_video_dir="videos", **context_args)
    page = ctx.new_page()
    page.set_default_timeout(config.TIMEOUT_MS)
    yield page
    allure.attach(page.screenshot(full_page=True), "Скриншот", allure.attachment_type.PNG)
    video = page.video
    ctx.close()
    rep = getattr(request.node, "rep_call", None)
    if rep and rep.failed and video:
        allure.attach.file(video.path(), "Видео падения", allure.attachment_type.WEBM)


@pytest.fixture
def page(browser, request):
    yield from _page(browser, request, viewport={"width": 1366, "height": 768})


@pytest.fixture(params=["iPhone 13", "Pixel 5"])
def mobile_page(browser, request, playwright_instance):
    allure.dynamic.parameter("Устройство", request.param)
    yield from _page(browser, request, **playwright_instance.devices[request.param])


@pytest.fixture(scope="session")
def api():
    return BookingClient()


@pytest.fixture(scope="session")
def token(api):
    return api.auth()


@pytest.fixture
def booking(api, token):
    """Своё бронирование на тест; удаляется в teardown."""
    data = new_booking()
    created = api.create(data).json()
    yield created["bookingid"], data
    with allure.step("Teardown: удалить созданное бронирование"):
        api.delete(created["bookingid"], token)


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="session")
def payments_service(tmp_path_factory):
    """URL и строка подключения к БД Payments API.

    В CI сервис уже запущен на PostgreSQL (PAYMENTS_URL + DATABASE_URL).
    Локально без Docker — поднимаем uvicorn на свободном порту с отдельной SQLite на каждый поток xdist.
    """
    if config.PAYMENTS_URL:
        yield config.PAYMENTS_URL, config.PAYMENTS_DB_URL
        return
    db_url = f"sqlite:///{tmp_path_factory.mktemp('payments') / 'payments.db'}"
    port = _free_port()
    cmd = [sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(port), "--log-level", "warning"]
    proc = subprocess.Popen(cmd,
                            env={**os.environ, "DATABASE_URL": db_url, "API_KEY": config.PAYMENTS_API_KEY})
    url = f"http://127.0.0.1:{port}"
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        try:
            if requests.get(f"{url}/health", timeout=1).ok:
                break
        except requests.ConnectionError:
            time.sleep(0.2)
    else:
        proc.kill()
        pytest.fail("Payments API не поднялся за 20 с")
    yield url, db_url
    proc.terminate()
    proc.wait(10)


@pytest.fixture(scope="session")
def payments(payments_service):
    return PaymentsClient(payments_service[0])


@pytest.fixture(scope="session")
def payments_db(payments_service):
    return Db(payments_service[1])


@pytest.fixture
def new_account(payments):
    """Фабрика счетов: каждый тест создаёт свои счета с уникальным владельцем."""
    def make(currency: str = "RUB", balance: str = "1000.00") -> dict:
        resp = payments.create_account(f"Autotest {uuid.uuid4().hex[:8]}", currency, balance)
        assert resp.status_code == 201, f"Счёт не создан: {resp.status_code} {resp.text}"
        return resp.json()
    return make


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    rep = (yield).get_result()
    setattr(item, f"rep_{rep.when}", rep)


def pytest_sessionfinish(session):
    results = Path(session.config.option.allure_report_dir or "allure-results")
    if results.exists():
        (results / "environment.properties").write_text(
            f"UI={config.UI_BASE_URL}\nAPI={config.API_BASE_URL}\n"
            f"Payments={config.PAYMENTS_URL or 'local uvicorn + SQLite'}\nPython={platform.python_version()}\n"
            f"Browser=Chromium\nOS={platform.system()}\n", encoding="utf-8")
