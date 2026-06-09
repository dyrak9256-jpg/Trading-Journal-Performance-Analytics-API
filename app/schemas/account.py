from pydantic import BaseModel, Field
from decimal import Decimal
from datetime import datetime


class AccountCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    broker: str = Field(pattern="^(BINANCE|BYBIT|MT4|MT5)$")
    initial_balance: Decimal = Field(gt=0, decimal_places=4)
    currency: str = Field(default="USD", max_length=10)


class AccountUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=100)
    initial_balance: Decimal | None = Field(None, gt=0, decimal_places=4)
    currency: str | None = Field(None, max_length=10)


class AccountResponse(BaseModel):
    id: int
    user_id: int
    name: str
    broker: str
    initial_balance: Decimal
    currency: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True