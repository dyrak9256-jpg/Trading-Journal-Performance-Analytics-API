import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError
from datetime import datetime, timedelta

from app.models.user import User
from app.models.trade import Trade
from app.models.strategy import Strategy
from app.models.account import Account
from app.schemas.user import UserCreate, UserLogin
from app.schemas.trade import TradeCreate, TradeFilter
from app.schemas.strategy import StrategyCreate
from app.services.auth_service import register_user, authenticate_user
from app.services.strategy_service import create_strategy, get_user_strategies, get_strategy_by_id
from app.services.trade_service import create_trade, get_trades, get_trade_by_id, bulk_create_trades

@pytest.fixture
def mock_user():
    return User(id=1, email="test@example.com", hashed_password="hashed_password")

@pytest.fixture
def mock_account():
    return Account(id=10, user_id=1)

@pytest.fixture
def mock_trade():
    t = Trade(id=100, user_id=1, account_id=10, ticker="BTCUSDT", entry_price=50000.0, quantity=1.0, direction="LONG", is_deleted=False)
    t.account = Account(id=10, user_id=1)
    return t

@pytest.fixture
def mock_db():
    db = AsyncMock()
    db.execute = AsyncMock()
    db.commit = AsyncMock()
    db.rollback = AsyncMock()
    db.refresh = AsyncMock()
    db.delete = AsyncMock()
    db.add = AsyncMock()
    db.add_all = AsyncMock()
    return db


# ==================== AUTH SERVICE TESTS ====================

@pytest.mark.asyncio
async def test_register_user_negative_email_exists(mock_db, mock_user):
    """Негативный: Регистрация падает, если email уже занят."""
    mock_execute_result = MagicMock()
    mock_execute_result.scalar_one_or_none.return_value = mock_user
    mock_db.execute.return_value = mock_execute_result
    
    data = UserCreate(email="test@example.com", password="Password123")
    with pytest.raises(HTTPException) as exc_info:
        await register_user(mock_db, data)
    assert exc_info.value.status_code == 400
    assert "Email already registered" in exc_info.value.detail

@pytest.mark.asyncio
async def test_register_user_sqlalchemy_error(mock_db):
    """Негативный: Ошибка базы данных при фиксации пользователя."""
    mock_execute_result = MagicMock()
    mock_execute_result.scalar_one_or_none.return_value = None  # Email свободен
    mock_db.execute.return_value = mock_execute_result
    
    mock_db.commit.side_effect = SQLAlchemyError("DB Error")
    
    data = UserCreate(email="new@example.com", password="Password123")
    with pytest.raises(HTTPException) as exc_info:
        await register_user(mock_db, data)
    assert exc_info.value.status_code == 500
    mock_db.rollback.assert_called_once()

@pytest.mark.asyncio
async def test_authenticate_user_database_error(mock_db):
    """Негативный: Ошибка базы данных при попытке аутентификации."""
    mock_db.execute.side_effect = SQLAlchemyError("DB Error")
    data = UserLogin(email="test@example.com", password="Password123")
    with pytest.raises(HTTPException) as exc_info:
        await authenticate_user(mock_db, data)
    assert exc_info.value.status_code == 500


# ==================== STRATEGY SERVICE TESTS ====================

@pytest.mark.asyncio
async def test_create_strategy_database_error(mock_db, mock_user):
    """Негативный: Ошибка базы данных при создании стратегии."""
    mock_db.commit.side_effect = SQLAlchemyError("DB Error")
    data = StrategyCreate(name="Fail Strategy", description="Desc")
    with pytest.raises(HTTPException) as exc_info:
        await create_strategy(mock_db, data, mock_user)
    assert exc_info.value.status_code == 500
    mock_db.rollback.assert_called_once()

@pytest.mark.asyncio
async def test_get_user_strategies_database_error(mock_db, mock_user):
    """Негативный: Ошибка базы данных при получении списка стратегий."""
    mock_db.execute.side_effect = SQLAlchemyError("DB Error")
    with pytest.raises(HTTPException) as exc_info:
        await get_user_strategies(mock_db, mock_user)
    assert exc_info.value.status_code == 500

@pytest.mark.asyncio
async def test_get_strategy_by_id_negative_access_denied(mock_db, mock_user):
    """Негативный: Попытка получить чужую стратегию (HTTP 403)."""
    foreign_strategy = MagicMock(spec=Strategy)
    foreign_strategy.id = 50
    foreign_strategy.user_id = 999 
    foreign_strategy.name = "Foreign Strategy"
    
    mock_execute_result = MagicMock()
    mock_execute_result.scalar_one_or_none.return_value = foreign_strategy
    mock_db.execute.return_value = mock_execute_result

    with pytest.raises(HTTPException) as exc_info:
        await get_strategy_by_id(mock_db, 50, mock_user)
    assert exc_info.value.status_code == 403
    assert "Access denied" in exc_info.value.detail


# ==================== TRADE SERVICE TESTS ====================

@pytest.mark.asyncio
async def test_create_trade_database_error(mock_db, mock_user, mock_account):
    """Негативный: Ошибка базы данных при сохранении сделки."""
    with patch("app.services.trade_service._verify_account_ownership", AsyncMock(return_value=mock_account)):
        mock_db.commit.side_effect = SQLAlchemyError("DB Error")
        
        entry_time = datetime.utcnow()
        exit_time = entry_time + timedelta(minutes=15) 
        
        data = TradeCreate(
            account_id=10, ticker="BTCUSDT", timeframe="H1", direction="LONG",
            entry_price=50000.0, exit_price=51000.0, quantity=1.0, gross_pnl=100.0, commission=10.0,
            entry_at=entry_time, exit_at=exit_time
        )
        with pytest.raises(HTTPException) as exc_info:
            await create_trade(mock_db, data, mock_user)
        assert exc_info.value.status_code == 500
        mock_db.rollback.assert_called_once()

@pytest.mark.asyncio
async def test_get_trades_database_error(mock_db, mock_user, mock_account):
    """Негативный: Ошибка бд при получении списка сделок с фильтрами."""
    with patch("app.services.trade_service._verify_account_ownership", AsyncMock(return_value=mock_account)):
        mock_db.execute.side_effect = SQLAlchemyError("DB Error")
        filters = TradeFilter(account_id=10)
        with pytest.raises(HTTPException) as exc_info:
            await get_trades(mock_db, filters, mock_user)
        assert exc_info.value.status_code == 500

@pytest.mark.asyncio
async def test_get_trade_by_id_negative_not_found(mock_db, mock_user):
    """Негативный: Запрос несуществующей сделки (HTTP 404)."""
    mock_execute_result = MagicMock()
    mock_execute_result.scalar_one_or_none.return_value = None  # Сделка не найдена в БД
    mock_db.execute.return_value = mock_execute_result

    with pytest.raises(HTTPException) as exc_info:
        await get_trade_by_id(mock_db, 999, mock_user)
    assert exc_info.value.status_code == 404


# ==================== BULK TRADES TESTS ====================

@pytest.mark.asyncio
async def test_bulk_create_trades_positive_success(mock_db, mock_user, mock_account):
    """Позитивный: Успешный массовый импорт валидных сделок."""
    with patch("app.services.trade_service._verify_account_ownership", AsyncMock(return_value=mock_account)):
        valid_trades = [
            {"ticker": "BTCUSDT", "entry_price": 50000.0, "quantity": 1.0, "direction": "LONG", "gross_pnl": 100.0, "commission": 5.0, "timeframe": "H1"},
            {"ticker": "ETHUSDT", "entry_price": 3000.0, "quantity": 2.0, "direction": "SHORT", "gross_pnl": -50.0, "commission": 2.0, "timeframe": "H1"}
        ]
        inserted_count = await bulk_create_trades(mock_db, valid_trades, 10, mock_user)
        assert inserted_count == 2
        assert mock_db.add_all.called
        mock_db.commit.assert_called_once()

@pytest.mark.asyncio
async def test_bulk_create_trades_no_valid_trades(mock_db, mock_user, mock_account):
    """Негативный: Передача пустого списка на импорт."""
    with patch("app.services.trade_service._verify_account_ownership", AsyncMock(return_value=mock_account)):
        with pytest.raises(HTTPException) as exc_info:
            await bulk_create_trades(mock_db, [], 10, mock_user)
        assert exc_info.value.status_code == 400

@pytest.mark.asyncio
async def test_bulk_create_trades_database_error(mock_db, mock_user, mock_account):
    """Негативный: Падение базы при сохранении пачки сделок."""
    with patch("app.services.trade_service._verify_account_ownership", AsyncMock(return_value=mock_account)):
        mock_db.commit.side_effect = SQLAlchemyError("DB Error")
        valid_trade_dict = {"ticker": "BTCUSDT", "entry_price": 50000.0, "quantity": 1.0, "direction": "LONG", "gross_pnl": 0.0, "commission": 0.0, "timeframe": "H1"}
        with pytest.raises(HTTPException) as exc_info:
            await bulk_create_trades(mock_db, [valid_trade_dict], 10, mock_user)
        assert exc_info.value.status_code == 500
        mock_db.rollback.assert_called_once()

@pytest.mark.asyncio
async def test_authenticate_user_database_error():
    """Покрываем блок except SQLAlchemyError в authenticate_user (Строки 70-84)"""
    mock_db = AsyncMock()
    mock_db.execute.side_effect = SQLAlchemyError("Database connection timed out")
    
    login_data = UserLogin(email="test@example.com", password="securepassword123")
    
    with pytest.raises(HTTPException) as exc_info:
        await authenticate_user(db=mock_db, login_data=login_data)
        
    assert exc_info.value.status_code == 500
    assert exc_info.value.detail == "Database error occurred"