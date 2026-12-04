import allure
import pytest
from playwright.sync_api import expect

from data.users import LOCKED, PASSWORD, STANDARD
from pages.saucedemo import LoginPage

pytestmark = pytest.mark.ui


@allure.feature("Вход")
class TestLogin:
    @allure.title("Успешный вход")
    def test_login(self, page):
        LoginPage(page).login(STANDARD).should_be_opened()

    @allure.title("Вход с ошибкой: {error}")
    @pytest.mark.parametrize("username, password, error", [
        (LOCKED, PASSWORD, "this user has been locked out"),
        (STANDARD, "wrong", "Username and password do not match"),
        (STANDARD, "", "Password is required"),
        ("", PASSWORD, "Username is required"),
    ])
    def test_login_error(self, page, username, password, error):
        login_page = LoginPage(page)
        login_page.login(username, password)
        expect(login_page.error).to_contain_text(error)


@allure.feature("Каталог и корзина")
class TestShop:
    @allure.title("Сортировка по цене: {option}")
    @pytest.mark.parametrize("option, reverse", [("Price (low to high)", False), ("Price (high to low)", True)])
    def test_sort_by_price(self, page, option, reverse):
        catalog = LoginPage(page).login(STANDARD)
        catalog.sort_by(option)
        assert catalog.prices() == sorted(catalog.prices(), reverse=reverse)

    @allure.title("Два товара в корзине")
    def test_add_to_cart(self, page):
        catalog = LoginPage(page).login(STANDARD)
        catalog.add_to_cart("Sauce Labs Backpack")
        catalog.add_to_cart("Sauce Labs Bike Light")
        expect(catalog.cart_badge).to_have_text("2")
        expect(catalog.open_cart().items).to_have_text(["Sauce Labs Backpack", "Sauce Labs Bike Light"])

    @allure.title("Оформление заказа")
    def test_checkout(self, page):
        catalog = LoginPage(page).login(STANDARD)
        catalog.add_to_cart("Sauce Labs Backpack")
        catalog.open_cart().checkout("Тест", "Покупатель", "101000")
        expect(page.get_by_role("heading", name="Thank you for your order!")).to_be_visible()
