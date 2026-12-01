"""Payments API: счета и переводы.

Бизнес-правила:
- сумма перевода > 0, не больше двух знаков после запятой;
- валюты счетов должны совпадать;
- на счёте списания должно хватать средств — иначе 409;
- заголовок Idempotency-Key обязателен: повтор с тем же ключом возвращает уже созданный перевод
  и не списывает деньги второй раз;
- все запросы, кроме /health, — с заголовком X-API-Key.

Известный дефект (оставлен намеренно, см. docs/bug-reports.md): BUG-PAY-001 — перевод на тот же счёт не запрещён.
"""
import os
from contextlib import asynccontextmanager
from decimal import Decimal
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, Header, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import Account, SessionLocal, Transfer, init_db

API_KEY = os.getenv("API_KEY", "demo-key")
Money = Annotated[Decimal, Field(gt=0, max_digits=14, decimal_places=2)]


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="Payments API", version="1.0.0", lifespan=lifespan)


def db():
    with SessionLocal() as s:
        yield s


def auth(x_api_key: Annotated[str | None, Header()] = None) -> None:
    if x_api_key != API_KEY:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid or missing X-API-Key")


DB = Annotated[Session, Depends(db)]


class AccountIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    owner: str = Field(min_length=1, max_length=100)
    currency: Literal["RUB", "USD", "EUR"]
    balance: Annotated[Decimal, Field(ge=0, max_digits=14, decimal_places=2)] = Decimal("0")


class AccountOut(BaseModel):
    id: int
    owner: str
    currency: str
    balance: str


class TransferIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    from_account_id: int
    to_account_id: int
    amount: Money


class TransferOut(BaseModel):
    id: int
    from_account_id: int
    to_account_id: int
    amount: str
    currency: str
    status: str


def _account(a: Account) -> AccountOut:
    return AccountOut(id=a.id, owner=a.owner, currency=a.currency, balance=f"{a.balance:.2f}")


def _transfer(t: Transfer) -> TransferOut:
    return TransferOut(id=t.id, from_account_id=t.from_account_id, to_account_id=t.to_account_id,
                       amount=f"{t.amount:.2f}", currency=t.currency, status=t.status)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/api/v1/accounts", status_code=201, dependencies=[Depends(auth)])
def create_account(body: AccountIn, s: DB) -> AccountOut:
    acc = Account(owner=body.owner, currency=body.currency, balance=body.balance)
    s.add(acc)
    s.commit()
    return _account(acc)


@app.get("/api/v1/accounts/{account_id}", dependencies=[Depends(auth)])
def get_account(account_id: int, s: DB) -> AccountOut:
    acc = s.get(Account, account_id)
    if not acc:
        raise HTTPException(404, "account not found")
    return _account(acc)


@app.post("/api/v1/transfers", status_code=201, dependencies=[Depends(auth)])
def create_transfer(body: TransferIn, s: DB,
                    idempotency_key: Annotated[str, Header(min_length=8, max_length=64)]) -> TransferOut:
    existing = s.scalar(select(Transfer).where(Transfer.idempotency_key == idempotency_key))
    if existing:
        return _transfer(existing)
    src = s.get(Account, body.from_account_id, with_for_update=True)
    dst = s.get(Account, body.to_account_id, with_for_update=True)
    if not src or not dst:
        raise HTTPException(404, "account not found")
    # BUG-PAY-001 (намеренно): нет проверки src.id == dst.id — перевод «самому себе» проходит.
    if src.currency != dst.currency:
        raise HTTPException(422, "currency mismatch")
    if src.balance < body.amount:
        raise HTTPException(409, "insufficient funds")
    src.balance -= body.amount
    dst.balance += body.amount
    t = Transfer(idempotency_key=idempotency_key, from_account_id=src.id, to_account_id=dst.id,
                 amount=body.amount, currency=src.currency)
    s.add(t)
    s.commit()
    return _transfer(t)


@app.get("/api/v1/transfers/{transfer_id}", dependencies=[Depends(auth)])
def get_transfer(transfer_id: int, s: DB) -> TransferOut:
    t = s.get(Transfer, transfer_id)
    if not t:
        raise HTTPException(404, "transfer not found")
    return _transfer(t)
