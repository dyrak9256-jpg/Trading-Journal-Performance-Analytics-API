import pytest
from pydantic import ValidationError
from app.schemas.account import AccountUpdate


def test_account_update_invalid_currency():
    """Тестируем кастомный валидатор currency в AccountUpdate"""
    with pytest.raises(ValidationError) as exc_info:
        AccountUpdate(currency="BTC")
        
    assert "Currency must be one of" in str(exc_info.value)


def test_account_update_currency_none():
    """Проверяем, что None проходит валидацию currency (покрываем ветку if v is None)"""
    schema = AccountUpdate(currency=None)
    assert schema.currency is None