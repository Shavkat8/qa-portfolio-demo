import allure
import pytest
from playwright.sync_api import expect

from data.users import LOCKED, STANDARD, User
from pages.saucedemo import LoginPage

pytestmark = pytest.mark.ui


@allure.epic("Интернет-магазин")
@allure.feature("Авторизация")
class TestAuth:
    @allure.title("Вход с корректными данными открывает каталог")
    @allure.severity(allure.severity_level.BLOCKER)
    def test_login_success(self, page):
        LoginPage(page).open().login(STANDARD).should_be_opened()

    @allure.title("Заблокированный пользователь видит ошибку")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_login_locked_user(self, page):
        login = LoginPage(page).open()
        login.login(LOCKED)
        with allure.step("Проверить текст ошибки"):
            expect(login.error()).to_contain_text("Sorry, this user has been locked out")

    @allure.title("Негативный вход: {case}")
    @pytest.mark.parametrize(
        "case, user, message",
        [
            ("неверный пароль", User("standard_user", "wrong"), "Username and password do not match"),
            ("пустой пароль", User("standard_user", ""), "Password is required"),
            ("пустой логин", User("", "secret_sauce"), "Username is required"),
        ],
        ids=["wrong-password", "empty-password", "empty-username"],
    )
    def test_login_negative(self, page, case, user, message):
        login = LoginPage(page).open()
        login.login(user)
        with allure.step(f"Ожидается ошибка: {message}"):
            expect(login.error()).to_contain_text(message)


@allure.epic("Интернет-магазин")
@allure.feature("Каталог и корзина")
class TestShop:
    @allure.title("Сортировка по цене: {option}")
    @pytest.mark.parametrize(
        "option, reverse", [("Price (low to high)", False), ("Price (high to low)", True)], ids=["asc", "desc"]
    )
    def test_sort_by_price(self, page, option, reverse):
        inv = LoginPage(page).open().login(STANDARD).sort_by(option)
        prices = inv.prices()
        assert prices == sorted(prices, reverse=reverse), f"Цены отсортированы неверно: {prices}"

    @allure.title("Добавление двух товаров: счётчик корзины и состав")
    def test_add_to_cart(self, page):
        inv = LoginPage(page).open().login(STANDARD)
        inv.add_to_cart("Sauce Labs Backpack").add_to_cart("Sauce Labs Bike Light")
        expect(inv.cart_badge()).to_have_text("2")
        cart = inv.open_cart()
        expect(cart.items()).to_have_text(["Sauce Labs Backpack", "Sauce Labs Bike Light"])

    @allure.title("E2E: вход → корзина → оформление заказа")
    @allure.severity(allure.severity_level.BLOCKER)
    def test_checkout_e2e(self, page):
        inv = LoginPage(page).open().login(STANDARD)
        cart = inv.add_to_cart("Sauce Labs Backpack").open_cart()
        cart.checkout("Тест", "Покупатель", "101000")
        with allure.step("Проверить подтверждение заказа"):
            expect(page.get_by_role("heading", name="Thank you for your order!")).to_be_visible()
