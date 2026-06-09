# app/schemas/analytics.py
from pydantic import BaseModel
from decimal import Decimal


class SessionBreakdown(BaseModel):
    session: str
    count: int
    total_pnl: Decimal


class DayBreakdown(BaseModel):
    day: str
    count: int
    total_pnl: Decimal


class AnalyticsSummary(BaseModel):
    total_trades: int
    win_rate: float
    profit_factor: float
    expectancy: Decimal
    max_drawdown_pct: float
    recovery_factor: float
    max_win_streak: int
    max_loss_streak: int
    positive_days: int
    negative_days: int
    total_net_pnl: Decimal
    avg_win: Decimal
    avg_loss: Decimal
    session_breakdown: list[SessionBreakdown]
    day_breakdown: list[DayBreakdown]