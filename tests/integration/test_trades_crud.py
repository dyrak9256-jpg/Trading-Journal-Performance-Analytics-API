# tests/integration/test_trades_crud.py
import pytest
from httpx import AsyncClient
from datetime import datetime, timedelta


@pytest.mark.asyncio
async def test_create_trade(client: AsyncClient):
    register_data = {
        "email": "trader@example.com",
        "password": "SecurePass123"
    }
    await client.post("/api/v1/auth/register", json=register_data)
    login_response = await client.post("/api/v1/auth/login", json=register_data)
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    account_data = {
        "name": "Test Account",
        "broker": "BINANCE",
        "initial_balance": "10000.0000",
        "currency": "USD"
    }
    account_response = await client.post(
        "/api/v1/accounts/",
        json=account_data,
        headers=headers
    )
    account_id = account_response.json()["id"]
    
    now = datetime.utcnow()
    trade_data = {
        "account_id": account_id,
        "ticker": "BTCUSDT",
        "timeframe": "M5",
        "direction": "LONG",
        "entry_price": "50000.00000000",
        "exit_price": "51000.00000000",
        "quantity": "0.10000000",
        "gross_pnl": "100.0000",
        "commission": "10.0000",
        "entry_at": now.isoformat(),
        "exit_at": (now + timedelta(hours=1)).isoformat()
    }
    
    response = await client.post(
        "/api/v1/trades/",
        json=trade_data,
        headers=headers
    )
    
    assert response.status_code == 201
    data = response.json()
    assert data["ticker"] == "BTCUSDT"
    assert data["net_pnl"] == "90.0000"


@pytest.mark.asyncio
async def test_list_trades(client: AsyncClient):
    register_data = {
        "email": "listtrader@example.com",
        "password": "SecurePass123"
    }
    await client.post("/api/v1/auth/register", json=register_data)
    login_response = await client.post("/api/v1/auth/login", json=register_data)
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    account_data = {
        "name": "Test Account",
        "broker": "BINANCE",
        "initial_balance": "10000.0000",
        "currency": "USD"
    }
    account_response = await client.post(
        "/api/v1/accounts/",
        json=account_data,
        headers=headers
    )
    account_id = account_response.json()["id"]
    
    response = await client.get(
        f"/api/v1/trades/?account_id={account_id}",
        headers=headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "total" in data
    assert "items" in data
    assert isinstance(data["items"], list)