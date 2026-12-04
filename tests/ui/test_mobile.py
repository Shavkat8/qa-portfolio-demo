import allure
import pytest
from playwright.sync_api import expect

from data.users import STANDARD
from pages.saucedemo import LoginPage

pytestmark = [pytest.mark.ui, pytest.mark.mobile]


@allure.feature("Мобильная версия")
class TestMobile:
    @allure.title("Каталог помещается по ширине экрана")
    def test_no_horizontal_scroll(self, mobile_page):
        LoginPage(mobile_page).login(STANDARD).should_be_opened()
        page_width, screen_width = mobile_page.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
        assert page_width <= screen_width

    @allure.title("Товар добавляется в корзину")
    def test_add_to_cart(self, mobile_page):
        catalog = LoginPage(mobile_page).login(STANDARD)
        catalog.add_to_cart("Sauce Labs Onesie")
        expect(catalog.cart_badge).to_have_text("1")
