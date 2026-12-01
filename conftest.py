import platform
from pathlib import Path

import allure
import pytest
from playwright.sync_api import sync_playwright

import config
from api.client import BookingClient
from data.bookings import new_booking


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


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    rep = (yield).get_result()
    setattr(item, f"rep_{rep.when}", rep)


def pytest_sessionfinish(session):
    results = Path(session.config.option.allure_report_dir or "allure-results")
    if results.exists():
        (results / "environment.properties").write_text(
            f"UI={config.UI_BASE_URL}\nAPI={config.API_BASE_URL}\nPython={platform.python_version()}\n"
            f"Browser=Chromium\nOS={platform.system()}\n", encoding="utf-8")
