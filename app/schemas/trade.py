from pydantic import BaseModel, Field
from decimal import Decimal
from datetime import datetime


class TradeCreate(BaseModel):
    account_id: int
    strategy_id: int | None = None
    ticker: str = Field(min_length=1, max_length=20)
    timeframe: str = Field(pattern="^(M1|M5|M15|H1|H4|D1)$")
    direction: str = Field(pattern="^(LONG|SHORT)$")
    entry_price: Decimal = Field(gt=0, decimal_places=8)
    exit_price: Decimal = Field(gt=0, decimal_places=8)
    quantity: Decimal = Field(gt=0, decimal_places=8)
    stop_loss: Decimal | None = Field(None, gt=0, decimal_places=8)
    take_profit: Decimal | None = Field(None, gt=0, decimal_places=8)
    gross_pnl: Decimal = Field(decimal_places=4)
    commission: Decimal = Field(default=Decimal("0.0000"), ge=0, decimal_places=4)
    entry_at: datetime
    exit_at: datetime


class TradeUpdate(BaseModel):
    strategy_id: int | None = None
    ticker: str | None = Field(None, min_length=1, max_length=20)
    timeframe: str | None = Field(None, pattern="^(M1|M5|M15|H1|H4|D1)$")
    direction: str | None = Field(None, pattern="^(LONG|SHORT)$")
    entry_price: Decimal | None = Field(None, gt=0, decimal_places=8)
    exit_price: Decimal | None = Field(None, gt=0, decimal_places=8)
    quantity: Decimal | None = Field(None, gt=0, decimal_places=8)
    stop_loss: Decimal | None = Field(None, gt=0, decimal_places=8)
    take_profit: Decimal | None = Field(None, gt=0, decimal_places=8)
    gross_pnl: Decimal | None = Field(None, decimal_places=4)
    commission: Decimal | None = Field(None, ge=0, decimal_places=4)
    entry_at: datetime | None = None
    exit_at: datetime | None = None


class TradeResponse(BaseModel):
    id: int
    account_id: int
    strategy_id: int | None
    ticker: str
    timeframe: str
    direction: str
    entry_price: Decimal
    exit_price: Decimal
    quantity: Decimal
    stop_loss: Decimal | None
    take_profit: Decimal | None
    gross_pnl: Decimal
    commission: Decimal
    net_pnl: Decimal
    entry_at: datetime
    exit_at: datetime
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TradeFilter(BaseModel):
    account_id: int
    ticker: str | None = None
    timeframe: str | None = None
    sort_by: str = Field(default="entry_at", pattern="^(entry_at|net_pnl)$")
    order: str = Field(default="desc", pattern="^(asc|desc)$")
    limit: int = Field(default=50, ge=1, le=100)
    offset: int = Field(default=0, ge=0)


class TradeListResponse(BaseModel):
    total: int
    items: list[TradeResponse]