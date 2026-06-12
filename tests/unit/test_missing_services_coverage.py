import json
import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import HTTPException, Request, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.models.user import User
from app.models.strategy import Strategy
from app.models.trade import Trade
from app.models.account import Account
from app.schemas.strategy import StrategyUpdate
from app.schemas.trade import TradeUpdate, TradeFilter
from app.services.strategy_service import update_strategy, delete_strategy
from app.services.trade_service import update_trade, delete_trade, get_trades
from app.dependencies.auth import get_current_user
from app.middleware.error_handler import sqlalchemy_exception_handler, generic_exception_handler

# ==============================================================================
# ФИКСТУРЫ ДЛЯ БАЗЫ ДАННЫХ И МОДЕЛЕЙ
# ==============================================================================

@pytest.fixture
def mock_db():
    db = AsyncMock()
    db.execute = AsyncMock()
    db.commit = AsyncMock()
    db.rollback = AsyncMock()
    db.refresh = AsyncMock()
    db.delete = AsyncMock()
    return db

@pytest.fixture
def mock_user():
    user = MagicMock(spec=User)
    user.id = 1
    user.email = "test@example.com"
    return user

@pytest.fixture
def mock_strategy():
    strategy = MagicMock(spec=Strategy)
    strategy.id = 50
    strategy.user_id = 1
    strategy.name = "Old Strategy"
    strategy.description = "Old Desc"
    return strategy

@pytest.fixture
def mock_trade():
    trade = MagicMock(spec=Trade)
    trade.id = 100
    trade.account_id = 10
    trade.gross_pnl = 100.0
    trade.commission = 5.0
    trade.net_pnl = 95.0
    trade.is_deleted = False
    
    mock_account = MagicMock(spec=Account)
    mock_account.user_id = 1
    trade.account = mock_account
    return trade

# ==============================================================================
# ТЕСТЫ ДЛЯ STRATEGY_SERVICE 
# ==============================================================================

@pytest.mark.asyncio
async def test_update_strategy_integrity_error(mock_db, mock_user, mock_strategy):
    """Покрытие: Перехват IntegrityError при обновлении стратегии."""
    strategy_data = StrategyUpdate(name="Conflicting Name")
    
    with patch("app.services.strategy_service.get_strategy_by_id", AsyncMock(return_value=mock_strategy)):
        mock_db.commit.side_effect = IntegrityError("orig", "params", "statement")
        
        with pytest.raises(HTTPException) as exc_info:
            await update_strategy(mock_db, 50, strategy_data, mock_user)
            
        assert exc_info.value.status_code == status.HTTP_400_BAD_REQUEST
        assert exc_info.value.detail == "Invalid strategy data"
        mock_db.rollback.assert_called_once()

@pytest.mark.asyncio
async def test_update_strategy_sqlalchemy_error(mock_db, mock_user, mock_strategy):
    """Покрытие: Перехват SQLAlchemyError при обновлении стратегии."""
    strategy_data = StrategyUpdate(description="New Description")
    
    with patch("app.services.strategy_service.get_strategy_by_id", AsyncMock(return_value=mock_strategy)):
        mock_db.commit.side_effect = SQLAlchemyError("Generic DB error")
        
        with pytest.raises(HTTPException) as exc_info:
            await update_strategy(mock_db, 50, strategy_data, mock_user)
            
        assert exc_info.value.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        assert exc_info.value.detail == "Database error occurred"
        mock_db.rollback.assert_called_once()

@pytest.mark.asyncio
async def test_delete_strategy_sqlalchemy_error(mock_db, mock_user, mock_strategy):
    """Покрытие: Перехват SQLAlchemyError при удалении стратегии."""
    with patch("app.services.strategy_service.get_strategy_by_id", AsyncMock(return_value=mock_strategy)):
        mock_db.commit.side_effect = SQLAlchemyError("Delete failed")
        
        with pytest.raises(HTTPException) as exc_info:
            await delete_strategy(mock_db, 50, mock_user)
            
        assert exc_info.value.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        assert exc_info.value.detail == "Database error occurred"
        mock_db.rollback.assert_called_once()

# ==============================================================================
# ТЕСТЫ ДЛЯ TRADE_SERVICE 
# ==============================================================================

@pytest.mark.asyncio
async def test_get_trades_with_all_filters_and_sorting(mock_db, mock_user):
    """Покрытие: Проход по всем веткам условий if (ticker, timeframe, order) в get_trades."""
    with patch("app.services.trade_service._verify_account_ownership", AsyncMock()):
        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 1
        
        mock_trades_result = MagicMock()
        mock_trades_result.scalars.return_value.all.return_value = [MagicMock(spec=Trade)]
        
        mock_db.execute.side_effect = [mock_count_result, mock_trades_result]
        
        filters = TradeFilter(
            account_id=10,
            ticker="btc_usd",  
            timeframe="1h",     
            sort_by="net_pnl",
            order="asc",
            offset=0,
            limit=10
        )
        
        response = await get_trades(mock_db, filters, mock_user)
        assert response["total"] == 1
        assert len(response["items"]) == 1

@pytest.mark.asyncio
async def test_update_trade_integrity_error(mock_db, mock_user, mock_trade):
    """Покрытие: Перехват IntegrityError при обновлении сделки."""
    trade_data = TradeUpdate(gross_pnl=200.0, commission=10.0)
    
    with patch("app.services.trade_service.get_trade_by_id", AsyncMock(return_value=mock_trade)):
        mock_db.commit.side_effect = IntegrityError("orig", "params", "statement")
        
        with pytest.raises(HTTPException) as exc_info:
            await update_trade(mock_db, 100, trade_data, mock_user)
            
        assert exc_info.value.status_code == status.HTTP_400_BAD_REQUEST
        assert exc_info.value.detail == "Invalid trade data"
        mock_db.rollback.assert_called_once()

@pytest.mark.asyncio
async def test_update_trade_sqlalchemy_error(mock_db, mock_user, mock_trade):
    """Покрытие: Перехват SQLAlchemyError при обновлении сделки."""
    trade_data = TradeUpdate(ticker="ETHUSDT")
    
    with patch("app.services.trade_service.get_trade_by_id", AsyncMock(return_value=mock_trade)):
        mock_db.commit.side_effect = SQLAlchemyError("DB Error")
        
        with pytest.raises(HTTPException) as exc_info:
            await update_trade(mock_db, 100, trade_data, mock_user)
            
        assert exc_info.value.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        assert exc_info.value.detail == "Database error occurred"
        mock_db.rollback.assert_called_once()

@pytest.mark.asyncio
async def test_delete_trade_sqlalchemy_error(mock_db, mock_user, mock_trade):
    """Покрытие: Перехват SQLAlchemyError при soft-delete сделки."""
    with patch("app.services.trade_service.get_trade_by_id", AsyncMock(return_value=mock_trade)):
        mock_db.commit.side_effect = SQLAlchemyError("Soft delete failed")
        
        with pytest.raises(HTTPException) as exc_info:
            await delete_trade(mock_db, 100, mock_user)
            
        assert exc_info.value.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        assert exc_info.value.detail == "Failed to delete trade"
        mock_db.rollback.assert_called_once()

# ==============================================================================
# ТЕСТЫ ДЛЯ DEPENDENCIES/AUTH.PY 
# ==============================================================================

@pytest.mark.asyncio
@patch("app.dependencies.auth.decode_access_token")
async def test_get_current_user_token_expired(mock_decode, mock_db):
    """Покрытие: Токен протух (разница во времени > exp)."""
    expired_timestamp = (datetime.utcnow() - timedelta(hours=1)).timestamp()
    mock_decode.return_value = {"sub": "test@example.com", "exp": expired_timestamp}
    
    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(token="expired_token", db=mock_db)
        
    assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED
    assert exc_info.value.detail == "Token has expired"

@pytest.mark.asyncio
@patch("app.dependencies.auth.decode_access_token")
async def test_get_current_user_missing_claims(mock_decode, mock_db):
    """Покрытие: В токене отсутствует sub или exp claim."""
    mock_decode.return_value = {"exp": datetime.utcnow().timestamp() + 1000}
    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(token="invalid", db=mock_db)
    assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED

    mock_decode.return_value = {"sub": "user@test.com"}
    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(token="invalid", db=mock_db)
    assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED

@pytest.mark.asyncio
@patch("app.dependencies.auth.decode_access_token")
async def test_get_current_user_database_error(mock_decode, mock_db):
    """Покрытие: Ошибка базы данных во время получения пользователя по email."""
    future_timestamp = (datetime.utcnow() + timedelta(hours=1)).timestamp()
    mock_decode.return_value = {"sub": "error@example.com", "exp": future_timestamp}
    
    mock_db.execute.side_effect = Exception("DB Connection crash")
    
    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(token="valid_token", db=mock_db)
        
    assert exc_info.value.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    assert exc_info.value.detail == "Database error"

@pytest.mark.asyncio
@patch("app.dependencies.auth.decode_access_token")
async def test_get_current_user_token_decode_returns_none(mock_decode, mock_db):
    """Покрытие: decode_access_token вернул None."""
    mock_decode.return_value = None
    
    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(token="completely_invalid_token", db=mock_db)
        
    assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED
    assert exc_info.value.detail == "Could not validate credentials"

# ==============================================================================
# ТЕСТЫ ДЛЯ MIDDLEWARE/ERROR_HANDLER.PY 
# ==============================================================================

@pytest.mark.asyncio
async def test_sqlalchemy_exception_handler_coverage():
    """Покрытие: sqlalchemy_exception_handler (строки 24-25 в error_handler.py)."""
    mock_request = MagicMock(spec=Request)
    mock_request.url = MagicMock()
    mock_request.url.path = "/test-db-error"
    
    exc = SQLAlchemyError("Database connection drop mock")
    
    response = await sqlalchemy_exception_handler(mock_request, exc)
    
    assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    assert json.loads(response.body) == {"detail": "Database error occurred"}

@pytest.mark.asyncio
async def test_generic_exception_handler_coverage():
    """Покрытие: generic_exception_handler (строки 32-33 в error_handler.py)."""
    mock_request = MagicMock(spec=Request)
    mock_request.url = MagicMock()
    mock_request.url.path = "/test-unexpected-error"
    
    exc = ValueError("Deep python panic")
    
    response = await generic_exception_handler(mock_request, exc)
    
    assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    assert json.loads(response.body) == {"detail": "Internal server error"}