import pytest
from decimal import Decimal
from datetime import datetime
import pandas as pd
import numpy as np


def test_win_rate_calculation():
    trades = [
        {"net_pnl": 100},
        {"net_pnl": -50},
        {"net_pnl": 75},
        {"net_pnl": -25}
    ]
    df = pd.DataFrame(trades)
    
    winning_trades = (df["net_pnl"] > 0).sum()
    total_trades = len(df)
    win_rate = (winning_trades / total_trades) * 100
    
    assert win_rate == 50.0


def test_profit_factor_calculation():
    trades = [
        {"net_pnl": 100},
        {"net_pnl": 150},
        {"net_pnl": -50},
        {"net_pnl": -30}
    ]
    df = pd.DataFrame(trades)
    
    total_profit = df[df["net_pnl"] > 0]["net_pnl"].sum()
    total_loss = abs(df[df["net_pnl"] < 0]["net_pnl"].sum())
    profit_factor = total_profit / total_loss
    
    assert profit_factor == pytest.approx(3.125, 0.01)


def test_max_drawdown_calculation():
    initial_balance = 10000
    trades = [
        {"net_pnl": 500},
        {"net_pnl": -300},
        {"net_pnl": -400},
        {"net_pnl": 200}
    ]
    df = pd.DataFrame(trades)
    
    df["cumulative_pnl"] = df["net_pnl"].cumsum()
    df["equity"] = initial_balance + df["cumulative_pnl"]
    df["peak"] = df["equity"].cummax()
    df["drawdown"] = (df["peak"] - df["equity"]) / df["peak"] * 100
    
    max_drawdown = df["drawdown"].max()
    
    assert max_drawdown > 0
    assert max_drawdown < 10


def test_streak_calculation():
    trades = [
        {"net_pnl": 100},
        {"net_pnl": 50},
        {"net_pnl": 75},
        {"net_pnl": -30},
        {"net_pnl": -20}
    ]
    df = pd.DataFrame(trades)
    df["is_win"] = df["net_pnl"] > 0
    df["win_streak"] = (df["is_win"] != df["is_win"].shift()).cumsum()
    
    win_streaks = df[df["is_win"]].groupby("win_streak").size()
    max_win_streak = int(win_streaks.max())
    
    assert max_win_streak == 3