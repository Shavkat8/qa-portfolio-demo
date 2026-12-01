"""Контракт ответов Payments API: лишние поля и неверные типы — ошибка."""
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Account(_Strict):
    id: int
    owner: str
    currency: Literal["RUB", "USD", "EUR"]
    balance: str

    @field_validator("balance")
    @classmethod
    def money_format(cls, v: str) -> str:
        assert Decimal(v).as_tuple().exponent == -2, f"сумма не в формате 0.00: {v}"
        return v


class Transfer(_Strict):
    id: int
    from_account_id: int
    to_account_id: int
    amount: str
    currency: Literal["RUB", "USD", "EUR"]
    status: Literal["completed"]


class Error(_Strict):
    detail: str | list
