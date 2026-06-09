# app/services/analytics_engine.py
import logging
import pandas as pd
import numpy as np
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from starlette.concurrency import run_in_threadpool

from app.models.trade import Trade
from app.schemas.analytics import AnalyticsSummary, SessionBreakdown, DayBreakdown
from app.services.account_service import get_account_by_id
from app.models.user import User

logger = logging.getLogger(__name__)


def _empty_analytics_summary() -> AnalyticsSummary:
    return AnalyticsSummary(
        total_trades=0,
        win_rate=0.0,
        profit_factor=0.0,
        expectancy=Decimal("0.0000"),
        max_drawdown_pct=0.0,
        recovery_factor=0.0,
        max_win_streak=0,
        max_loss_streak=0,
        positive_days=0,
        negative_days=0,
        total_net_pnl=Decimal("0.0000"),
        avg_win=Decimal("0.0000"),
        avg_loss=Decimal("0.0000"),
        session_breakdown=[],
        day_breakdown=[]
    )


def _compute_analytics(trades: list, initial_balance: float) -> AnalyticsSummary:
    df = pd.DataFrame({
        "net_pnl": [float(t.net_pnl) for t in trades],
        "entry_at": [t.entry_at for t in trades],
        "exit_at": [t.exit_at for t in trades]
    })
    
    df["net_pnl"] = df["net_pnl"].astype('float64')
    df["is_win"] = df["net_pnl"] > 0
    df["is_loss"] = df["net_pnl"] < 0
    
    total_trades = len(df)
    winning_trades = int(df["is_win"].sum())
    losing_trades = int(df["is_loss"].sum())
    
    win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0.0
    
    total_profit = float(df[df["is_win"]]["net_pnl"].sum())
    total_loss = abs(float(df[df["is_loss"]]["net_pnl"].sum()))
    
    if total_loss < 1e-8:
        profit_factor = total_profit if total_profit > 0 else 0.0
    else:
        profit_factor = total_profit / total_loss
    
    avg_win = float(df[df["is_win"]]["net_pnl"].mean()) if winning_trades > 0 else 0.0
    avg_loss = abs(float(df[df["is_loss"]]["net_pnl"].mean())) if losing_trades > 0 else 0.0
    
    expectancy = (win_rate / 100 * avg_win) - ((100 - win_rate) / 100 * avg_loss)
    
    df["cumulative_pnl"] = df["net_pnl"].cumsum()
    df["equity"] = initial_balance + df["cumulative_pnl"]
    df["peak"] = df["equity"].cummax()
    df["drawdown"] = np.where(
        df["peak"] > 0,
        ((df["peak"] - df["equity"]) / df["peak"] * 100),
        0.0
    )
    
    max_drawdown_pct = float(df["drawdown"].max())
    max_drawdown_amount = float((df["peak"] - df["equity"]).max())
    
    total_net_pnl = float(df["net_pnl"].sum())
    
    if max_drawdown_amount > 1e-8:
        recovery_factor = total_net_pnl / max_drawdown_amount
    else:
        recovery_factor = 999.99 if total_net_pnl > 0 else 0.0
    
    if recovery_factor == float('inf') or recovery_factor > 999.99:
        recovery_factor = 999.99
    
    df["win_change"] = df["is_win"].astype(int).diff().fillna(0) != 0
    df["win_streak_group"] = df["win_change"].cumsum()
    win_streaks = df[df["is_win"]].groupby("win_streak_group").size()
    
    df["loss_change"] = df["is_loss"].astype(int).diff().fillna(0) != 0
    df["loss_streak_group"] = df["loss_change"].cumsum()
    loss_streaks = df[df["is_loss"]].groupby("loss_streak_group").size()
    
    max_win_streak = int(win_streaks.max()) if len(win_streaks) > 0 else 0
    max_loss_streak = int(loss_streaks.max()) if len(loss_streaks) > 0 else 0
    
    df["date"] = pd.to_datetime(df["entry_at"]).dt.date
    daily_pnl = df.groupby("date")["net_pnl"].sum()
    
    positive_days = int((daily_pnl > 0).sum())
    negative_days = int((daily_pnl < 0).sum())
    
    df_entry = pd.to_datetime(df["entry_at"])
    if df_entry.dt.tz is None:
        df["entry_at_utc"] = df_entry.dt.tz_localize('UTC')
    else:
        df["entry_at_utc"] = df_entry.dt.tz_convert('UTC')
    
    df["hour"] = df["entry_at_utc"].dt.hour
    df["session"] = pd.cut(
        df["hour"],
        bins=[-1, 7, 15, 24],
        labels=["ASIA", "LONDON", "NEWYORK"]
    ).astype(str)
    
    session_stats = df.groupby("session").agg(
        count=("net_pnl", "count"),
        total_pnl=("net_pnl", "sum")
    ).reset_index()
    
    session_breakdown = [
        SessionBreakdown(
            session=row["session"],
            count=int(row["count"]),
            total_pnl=Decimal(str(round(row["total_pnl"], 4)))
        )
        for _, row in session_stats.iterrows()
    ]
    
    df["day_name"] = pd.to_datetime(df["entry_at"]).dt.day_name()
    day_stats = df.groupby("day_name").agg(
        count=("net_pnl", "count"),
        total_pnl=("net_pnl", "sum")
    ).reset_index()
    
    day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    day_stats["day_name"] = pd.Categorical(day_stats["day_name"], categories=day_order, ordered=True)
    day_stats = day_stats.sort_values("day_name")
    
    day_breakdown = [
        DayBreakdown(
            day=row["day_name"],
            count=int(row["count"]),
            total_pnl=Decimal(str(round(row["total_pnl"], 4)))
        )
        for _, row in day_stats.iterrows()
    ]
    
    return AnalyticsSummary(
        total_trades=total_trades,
        win_rate=round(win_rate, 2),
        profit_factor=round(profit_factor, 2),
        expectancy=Decimal(str(round(expectancy, 4))),
        max_drawdown_pct=round(max_drawdown_pct, 2),
        recovery_factor=round(recovery_factor, 2),
        max_win_streak=max_win_streak,
        max_loss_streak=max_loss_streak,
        positive_days=positive_days,
        negative_days=negative_days,
        total_net_pnl=Decimal(str(round(total_net_pnl, 4))),
        avg_win=Decimal(str(round(avg_win, 4))),
        avg_loss=Decimal(str(round(avg_loss, 4))),
        session_breakdown=session_breakdown,
        day_breakdown=day_breakdown
    )


async def calculate_analytics(db: AsyncSession, account_id: int, user: User) -> AnalyticsSummary:
    logger.info(f"Calculating analytics for account {account_id}, user {user.id}")
    
    account = await get_account_by_id(db, account_id, user)
    
    result = await db.execute(
        select(Trade)
        .where(
            and_(
                Trade.account_id == account_id,
                Trade.is_deleted == False
            )
        )
        .order_by(Trade.entry_at.asc())
    )
    trades = list(result.scalars().all())
    
    trade_count = len(trades)
    
    if trade_count == 0:
        logger.warning(f"No trades found for account {account_id}")
        return _empty_analytics_summary()
    
    logger.info(f"Processing {trade_count} trades for analytics in threadpool")
    
    analytics = await run_in_threadpool(
        _compute_analytics,
        trades,
        float(account.initial_balance)
    )
    
    logger.info(
        f"Analytics calculated: Win Rate {analytics.win_rate}%, "
        f"Profit Factor {analytics.profit_factor}, "
        f"Total PnL {analytics.total_net_pnl}"
    )
    
    return analytics