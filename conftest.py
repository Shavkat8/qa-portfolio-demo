import os
import socket
import subprocess
import sys
import time
import uuid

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
def playwright():
    with sync_playwright() as p:
        p.selectors.set_test_id_attribute("data-test")
        yield p


@pytest.fixture(scope="session")
def browser(playwright):
    browser = playwright.chromium.launch(headless=config.HEADLESS)
    yield browser
    browser.close()


def open_page(browser, request, **options):
    context = browser.new_context(record_video_dir="videos", **options)
    page = context.new_page()
    yield page
    allure.attach(page.screenshot(), "Скриншот", allure.attachment_type.PNG)
    context.close()
    if request.node.failed:
        allure.attach.file(page.video.path(), "Видео", allure.attachment_type.WEBM)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    report = (yield).get_result()
    if report.when == "call":
        item.failed = report.failed


@pytest.fixture
def page(browser, request):
    yield from open_page(browser, request, viewport={"width": 1366, "height": 768})


@pytest.fixture(params=["iPhone 13", "Pixel 5"])
def mobile_page(browser, request, playwright):
    yield from open_page(browser, request, **playwright.devices[request.param])


@pytest.fixture(scope="session")
def api():
    return BookingClient()


@pytest.fixture(scope="session")
def token(api):
    return api.auth().json()["token"]


@pytest.fixture
def booking(api, token):
    created = api.create(new_booking()).json()
    yield created
    api.delete(created["bookingid"], token)


@pytest.fixture(scope="session")
def payments_service(tmp_path_factory):
    if config.PAYMENTS_URL:
        yield config.PAYMENTS_URL, config.DATABASE_URL
        return

    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    db_url = f"sqlite:///{tmp_path_factory.mktemp('db')}/payments.db"
    env = {**os.environ, "DATABASE_URL": db_url, "API_KEY": config.API_KEY}
    process = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(port)], env=env)
    for _ in range(100):
        try:
            requests.get(f"{url}/health", timeout=1)
            break
        except requests.ConnectionError:
            time.sleep(0.2)
    yield url, db_url
    process.terminate()
    process.wait()


@pytest.fixture(scope="session")
def payments(payments_service):
    return PaymentsClient(payments_service[0])


@pytest.fixture(scope="session")
def db(payments_service):
    return Db(payments_service[1])


@pytest.fixture
def new_account(payments):
    def create(currency="RUB", balance="1000.00"):
        resp = payments.create_account(f"Autotest {uuid.uuid4().hex[:8]}", currency, balance)
        assert resp.status_code == 201, resp.text
        return resp.json()["id"]
    return create
