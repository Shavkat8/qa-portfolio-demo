import allure
from playwright.sync_api import expect

from config import UI_BASE_URL
from data.users import PASSWORD


class LoginPage:
    def __init__(self, page):
        self.page = page
        self.error = page.get_by_test_id("error")

    @allure.step("Войти как {username}")
    def login(self, username, password=PASSWORD):
        self.page.goto(UI_BASE_URL)
        self.page.get_by_placeholder("Username").fill(username)
        self.page.get_by_placeholder("Password").fill(password)
        self.page.get_by_role("button", name="Login").click()
        return CatalogPage(self.page)


class CatalogPage:
    def __init__(self, page):
        self.page = page
        self.cart_badge = page.get_by_test_id("shopping-cart-badge")

    def should_be_opened(self):
        expect(self.page.get_by_test_id("title")).to_have_text("Products")

    @allure.step("Добавить в корзину {name}")
    def add_to_cart(self, name):
        item = self.page.get_by_test_id("inventory-item").filter(has_text=name)
        item.get_by_role("button", name="Add to cart").click()

    @allure.step("Сортировать: {option}")
    def sort_by(self, option):
        self.page.get_by_test_id("product-sort-container").select_option(label=option)

    def prices(self):
        return [float(p.strip("$")) for p in self.page.get_by_test_id("inventory-item-price").all_inner_texts()]

    @allure.step("Открыть корзину")
    def open_cart(self):
        self.page.get_by_test_id("shopping-cart-link").click()
        return CartPage(self.page)


class CartPage:
    def __init__(self, page):
        self.page = page
        self.items = page.get_by_test_id("inventory-item-name")

    @allure.step("Оформить заказ")
    def checkout(self, first_name, last_name, zip_code):
        self.page.get_by_role("button", name="Checkout").click()
        self.page.get_by_placeholder("First Name").fill(first_name)
        self.page.get_by_placeholder("Last Name").fill(last_name)
        self.page.get_by_placeholder("Zip/Postal Code").fill(zip_code)
        self.page.get_by_role("button", name="Continue").click()
        self.page.get_by_role("button", name="Finish").click()
