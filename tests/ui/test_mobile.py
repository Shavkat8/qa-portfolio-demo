import allure
import pytest
from playwright.sync_api import expect

from data.users import STANDARD
from pages.saucedemo import LoginPage

pytestmark = [pytest.mark.ui, pytest.mark.mobile]


@allure.epic("Интернет-магазин")
@allure.feature("Мобильная версия")
class TestMobile:
    @allure.title("Мобильная версия: вход и каталог без горизонтальной прокрутки")
    def test_mobile_catalog(self, mobile_page):
        LoginPage(mobile_page).open().login(STANDARD).should_be_opened()
        with allure.step("Ширина страницы не больше ширины экрана"):
            scroll_w, view_w = mobile_page.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
            assert scroll_w <= view_w, f"Горизонтальная прокрутка: {scroll_w}px > {view_w}px"

    @allure.title("Мобильная версия: товар добавляется в корзину")
    def test_mobile_add_to_cart(self, mobile_page):
        inv = LoginPage(mobile_page).open().login(STANDARD).add_to_cart("Sauce Labs Onesie")
        expect(inv.cart_badge()).to_have_text("1")
