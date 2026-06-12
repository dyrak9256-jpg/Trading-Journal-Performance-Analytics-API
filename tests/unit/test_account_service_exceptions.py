import pytest
from unittest.mock import AsyncMock, patch
from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError, IntegrityError

from app.models.user import User
from app.models.account import Account
from app.schemas.account import AccountCreate, AccountUpdate
from app.services.account_service import (
    create_account,
    get_user_accounts,
    get_account_by_id,
    update_account,
    delete_account,
)

@pytest.fixture
def mock_user():
    return User(id=1, email="test@example.com")

@pytest.fixture
def mock_account():
    return Account(id=10, user_id=1, name="Main", broker="Binance", currency="USD")

@pytest.fixture
def mock_db():
    db = AsyncMock()
    db.execute = AsyncMock()
    db.commit = AsyncMock()
    db.rollback = AsyncMock()
    db.refresh = AsyncMock()
    db.delete = AsyncMock()
    return db

@pytest.mark.asyncio
async def test_create_account_integrity_error(mock_db, mock_user):
    mock_db.commit.side_effect = IntegrityError("orig", "params", "orig_exc")
    data = AccountCreate(name="Duplicated", broker="Binance", initial_balance=100.0, currency="USD")
    
    with pytest.raises(HTTPException) as exc_info:
        await create_account(mock_db, data, mock_user)
    
    assert exc_info.value.status_code == 400
    mock_db.rollback.assert_called_once()

@pytest.mark.asyncio
async def test_create_account_sqlalchemy_error(mock_db, mock_user):
    mock_db.commit.side_effect = SQLAlchemyError("DB Crash")
    data = AccountCreate(name="Crash", broker="Binance", initial_balance=100.0, currency="USD")
    
    with pytest.raises(HTTPException) as exc_info:
        await create_account(mock_db, data, mock_user)
    
    assert exc_info.value.status_code == 500
    mock_db.rollback.assert_called_once()

@pytest.mark.asyncio
async def test_get_user_accounts_database_error(mock_db, mock_user):
    mock_db.execute.side_effect = SQLAlchemyError("DB Error")
    
    with pytest.raises(HTTPException) as exc_info:
        await get_user_accounts(mock_db, mock_user)
    
    assert exc_info.value.status_code == 500

@pytest.mark.asyncio
async def test_get_account_by_id_database_error(mock_db, mock_user):
    mock_db.execute.side_effect = SQLAlchemyError("DB Error")
    
    with pytest.raises(HTTPException) as exc_info:
        await get_account_by_id(mock_db, 10, mock_user)
    
    assert exc_info.value.status_code == 500

@pytest.mark.asyncio
async def test_update_account_integrity_error(mock_db, mock_user, mock_account):
    mock_db.commit.side_effect = IntegrityError("orig", "params", "orig_exc")
    data = AccountUpdate(name="Invalid Name")
    
    with patch("app.services.account_service.get_account_by_id", AsyncMock(return_value=mock_account)):
        with pytest.raises(HTTPException) as exc_info:
            await update_account(mock_db, 10, data, mock_user)
            
    assert exc_info.value.status_code == 400
    mock_db.rollback.assert_called_once()

@pytest.mark.asyncio
async def test_update_account_sqlalchemy_error(mock_db, mock_user, mock_account):
    mock_db.commit.side_effect = SQLAlchemyError("DB Error")
    data = AccountUpdate(name="Crash Name")
    
    with patch("app.services.account_service.get_account_by_id", AsyncMock(return_value=mock_account)):
        with pytest.raises(HTTPException) as exc_info:
            await update_account(mock_db, 10, data, mock_user)
            
    assert exc_info.value.status_code == 500
    mock_db.rollback.assert_called_once()

@pytest.mark.asyncio
async def test_delete_account_sqlalchemy_error(mock_db, mock_user, mock_account):
    mock_db.commit.side_effect = SQLAlchemyError("DB Error")
    
    with patch("app.services.account_service.get_account_by_id", AsyncMock(return_value=mock_account)):
        with pytest.raises(HTTPException) as exc_info:
            await delete_account(mock_db, 10, mock_user)
            
    assert exc_info.value.status_code == 500
    mock_db.rollback.assert_called_once()