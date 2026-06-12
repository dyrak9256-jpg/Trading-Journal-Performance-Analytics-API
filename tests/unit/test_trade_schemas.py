from datetime import datetime, timedelta
from decimal import Decimal
import pytest
from pydantic import ValidationError
from app.schemas.trade import TradeCreate, TradeFilter


def test_trade_create_invalid_timestamps():
    """Тестируем model_validator (exit_at <= entry_at) в TradeBase"""
    now = datetime.utcnow()
    with pytest.raises(ValidationError) as exc_info:
        TradeCreate(
            account_id=1,
            strategy_id=1,
            ticker="BTCUSDT",
            timeframe="H1",
            direction="LONG",
            entry_price=Decimal("50000"),
            exit_price=Decimal("51000"),
            quantity=Decimal("0.1"),
            gross_pnl=Decimal("100"),
            entry_at=now,
            exit_at=now - timedelta(hours=1)
        )
    assert "exit_at must be after entry_at" in str(exc_info.value)


def test_trade_filter_invalid_sort_by():
    """Тестируем валидатор sort_by в TradeFilter"""
    with pytest.raises(ValidationError) as exc_info:
        TradeFilter(account_id=1, sort_by="invalid_field")
    assert "sort_by must be one of" in str(exc_info.value)


def test_trade_filter_invalid_order():
    """Тестируем валидатор order в TradeFilter"""
    with pytest.raises(ValidationError) as exc_info:
        TradeFilter(account_id=1, order="UPWARD")
    assert "order must be one of" in str(exc_info.value)