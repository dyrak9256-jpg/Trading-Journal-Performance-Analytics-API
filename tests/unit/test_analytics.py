# tests/unit/test_analytics.py
import pytest
from decimal import Decimal
from datetime import datetime, timedelta
from app.services.analytics_engine import _compute_analytics


def test_empty_trades_analytics():
    from app.services.analytics_engine import _empty_analytics_summary
    
    result = _empty_analytics_summary()
    
    assert result.total_trades == 0
    assert result.win_rate == 0.0
    assert result.profit_factor == 0.0
    assert result.total_net_pnl == Decimal("0.0000")


def test_analytics_calculations():
    class MockTrade:
        def __init__(self, net_pnl, entry_at, exit_at):
            self.net_pnl = Decimal(str(net_pnl))
            self.entry_at = entry_at
            self.exit_at = exit_at
    
    now = datetime.utcnow()
    trades = [
        MockTrade(100, now, now + timedelta(hours=1)),
        MockTrade(-50, now + timedelta(hours=2), now + timedelta(hours=3)),
        MockTrade(75, now + timedelta(hours=4), now + timedelta(hours=5)),
        MockTrade(-25, now + timedelta(hours=6), now + timedelta(hours=7)),
    ]
    
    result = _compute_analytics(trades, 10000.0)
    
    assert result.total_trades == 4
    assert result.win_rate == 50.0
    assert result.total_net_pnl == Decimal("100.0000")
    assert result.avg_win == Decimal("87.5000")
    assert result.avg_loss == Decimal("37.5000")
    assert result.max_win_streak == 1
    assert result.max_loss_streak == 1


def test_analytics_profit_factor_no_losses():
    class MockTrade:
        def __init__(self, net_pnl, entry_at, exit_at):
            self.net_pnl = Decimal(str(net_pnl))
            self.entry_at = entry_at
            self.exit_at = exit_at
    
    now = datetime.utcnow()
    trades = [
        MockTrade(100, now, now + timedelta(hours=1)),
        MockTrade(200, now + timedelta(hours=2), now + timedelta(hours=3)),
    ]
    
    result = _compute_analytics(trades, 10000.0)
    
    assert result.win_rate == 100.0
    assert result.profit_factor == 300.0