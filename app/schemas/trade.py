# app/schemas/trade.py
from pydantic import BaseModel, Field, field_validator, model_validator
from datetime import datetime
from decimal import Decimal


class TradeBase(BaseModel):
    account_id: int
    strategy_id: int | None = None
    ticker: str = Field(..., min_length=1, max_length=20)
    timeframe: str = Field(..., max_length=10)
    direction: str = Field(..., max_length=10)
    entry_price: Decimal = Field(..., gt=0, decimal_places=8)
    exit_price: Decimal = Field(..., gt=0, decimal_places=8)
    quantity: Decimal = Field(..., gt=0, decimal_places=8)
    stop_loss: Decimal | None = Field(None, decimal_places=8)
    take_profit: Decimal | None = Field(None, decimal_places=8)
    gross_pnl: Decimal = Field(..., decimal_places=4)
    commission: Decimal = Field(default=Decimal("0.0000"), ge=0, decimal_places=4)
    entry_at: datetime
    exit_at: datetime

    @field_validator('ticker')
    @classmethod
    def validate_ticker(cls, v: str) -> str:
        return v.upper().strip()

    @field_validator('timeframe')
    @classmethod
    def validate_timeframe(cls, v: str) -> str:
        allowed = {'M1', 'M5', 'M15', 'H1', 'H4', 'D1'}
        if v.upper() not in allowed:
            raise ValueError(f'Timeframe must be one of {allowed}')
        return v.upper()

    @field_validator('direction')
    @classmethod
    def validate_direction(cls, v: str) -> str:
        allowed = {'LONG', 'SHORT'}
        if v.upper() not in allowed:
            raise ValueError(f'Direction must be LONG or SHORT')
        return v.upper()

    @model_validator(mode='after')
    def validate_timestamps(self):
        if self.exit_at <= self.entry_at:
            raise ValueError('exit_at must be after entry_at')
        return self


class TradeCreate(TradeBase):
    pass


class TradeUpdate(BaseModel):
    strategy_id: int | None = None
    ticker: str | None = Field(None, min_length=1, max_length=20)
    timeframe: str | None = Field(None, max_length=10)
    direction: str | None = Field(None, max_length=10)
    entry_price: Decimal | None = Field(None, gt=0, decimal_places=8)
    exit_price: Decimal | None = Field(None, gt=0, decimal_places=8)
    quantity: Decimal | None = Field(None, gt=0, decimal_places=8)
    stop_loss: Decimal | None = Field(None, decimal_places=8)
    take_profit: Decimal | None = Field(None, decimal_places=8)
    gross_pnl: Decimal | None = Field(None, decimal_places=4)
    commission: Decimal | None = Field(None, ge=0, decimal_places=4)
    entry_at: datetime | None = None
    exit_at: datetime | None = None


class TradeResponse(TradeBase):
    id: int
    net_pnl: Decimal
    created_at: datetime
    updated_at: datetime
    is_deleted: bool

    class Config:
        from_attributes = True


class TradeFilter(BaseModel):
    account_id: int
    ticker: str | None = None
    timeframe: str | None = None
    sort_by: str = Field(default="entry_at")
    order: str = Field(default="desc")
    limit: int = Field(default=50, ge=1, le=100)
    offset: int = Field(default=0, ge=0)

    @field_validator('sort_by')
    @classmethod
    def validate_sort_by(cls, v: str) -> str:
        allowed = {'entry_at', 'net_pnl'}
        if v not in allowed:
            raise ValueError(f'sort_by must be one of {allowed}')
        return v

    @field_validator('order')
    @classmethod
    def validate_order(cls, v: str) -> str:
        allowed = {'asc', 'desc'}
        if v.lower() not in allowed:
            raise ValueError(f'order must be one of {allowed}')
        return v.lower()


class TradeListResponse(BaseModel):
    total: int
    items: list[TradeResponse]