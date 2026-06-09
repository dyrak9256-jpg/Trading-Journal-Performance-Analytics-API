# app/schemas/account.py
from pydantic import BaseModel, Field, field_validator
from datetime import datetime
from decimal import Decimal


class AccountBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    broker: str = Field(..., min_length=1, max_length=50)
    initial_balance: Decimal = Field(..., ge=0, decimal_places=4)
    currency: str = Field(default="USD", max_length=10)

    @field_validator('broker')
    @classmethod
    def validate_broker(cls, v: str) -> str:
        allowed = {'BINANCE', 'BYBIT', 'MT4', 'MT5'}
        if v.upper() not in allowed:
            raise ValueError(f'Broker must be one of {allowed}')
        return v.upper()

    @field_validator('currency')
    @classmethod
    def validate_currency(cls, v: str) -> str:
        allowed = {'USD', 'EUR', 'RUB', 'USDT'}
        if v.upper() not in allowed:
            raise ValueError(f'Currency must be one of {allowed}')
        return v.upper()


class AccountCreate(AccountBase):
    pass


class AccountUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=100)
    initial_balance: Decimal | None = Field(None, ge=0, decimal_places=4)
    currency: str | None = Field(None, max_length=10)

    @field_validator('currency')
    @classmethod
    def validate_currency(cls, v: str | None) -> str | None:
        if v is None:
            return v
        allowed = {'USD', 'EUR', 'RUB', 'USDT'}
        if v.upper() not in allowed:
            raise ValueError(f'Currency must be one of {allowed}')
        return v.upper()


class AccountResponse(AccountBase):
    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True