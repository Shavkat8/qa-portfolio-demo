"""Тестовые пользователи учебного магазина (публичные данные saucedemo.com)."""
from dataclasses import dataclass

PASSWORD = "secret_sauce"


@dataclass(frozen=True)
class User:
    username: str
    password: str = PASSWORD


STANDARD = User("standard_user")
LOCKED = User("locked_out_user")
