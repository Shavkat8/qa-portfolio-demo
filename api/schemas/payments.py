from pydantic import BaseModel


class Account(BaseModel, extra="forbid", strict=True):
    id: int
    owner: str
    currency: str
    balance: str


class Transfer(BaseModel, extra="forbid", strict=True):
    id: int
    from_account_id: int
    to_account_id: int
    amount: str
    currency: str
    status: str
