"""Page Object интернет-магазина saucedemo.com."""
import allure
from playwright.sync_api import Page, expect

from config import UI_BASE_URL
from data.users import User


class LoginPage:
    def __init__(self, page: Page):
        self.page = page

    @allure.step("Открыть страницу входа")
    def open(self):
        self.page.goto(UI_BASE_URL)
        return self

    def login(self, user: User):
        with allure.step(f"Войти как «{user.username or '<пусто>'}»"):
            self.page.get_by_placeholder("Username").fill(user.username)
            self.page.get_by_placeholder("Password").fill(user.password)
            self.page.get_by_role("button", name="Login").click()
        return InventoryPage(self.page)

    def error(self):
        return self.page.get_by_test_id("error")


class InventoryPage:
    def __init__(self, page: Page):
        self.page = page

    @allure.step("Проверить, что открыт каталог")
    def should_be_opened(self):
        expect(self.page.get_by_test_id("title")).to_have_text("Products")
        return self

    def items(self):
        return self.page.get_by_test_id("inventory-item")

    @allure.step("Добавить в корзину: {name}")
    def add_to_cart(self, name: str):
        item = self.page.get_by_test_id("inventory-item").filter(has_text=name)
        item.get_by_role("button", name="Add to cart").click()
        return self

    @allure.step("Сортировать: {option}")
    def sort_by(self, option: str):
        self.page.get_by_test_id("product-sort-container").select_option(label=option)
        return self

    def prices(self) -> list[float]:
        return [float(t.strip("$")) for t in self.page.get_by_test_id("inventory-item-price").all_inner_texts()]

    def cart_badge(self):
        return self.page.get_by_test_id("shopping-cart-badge")

    @allure.step("Открыть корзину")
    def open_cart(self):
        self.page.get_by_test_id("shopping-cart-link").click()
        return CartPage(self.page)


class CartPage:
    def __init__(self, page: Page):
        self.page = page

    def items(self):
        return self.page.get_by_test_id("inventory-item-name")

    @allure.step("Оформить заказ: {first} {last}, {zip_code}")
    def checkout(self, first: str, last: str, zip_code: str):
        self.page.get_by_role("button", name="Checkout").click()
        self.page.get_by_placeholder("First Name").fill(first)
        self.page.get_by_placeholder("Last Name").fill(last)
        self.page.get_by_placeholder("Zip/Postal Code").fill(zip_code)
        self.page.get_by_role("button", name="Continue").click()
        self.page.get_by_role("button", name="Finish").click()
        return self
