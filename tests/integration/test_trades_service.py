# tests/integration/test_trades_service.py
import pytest
from httpx import AsyncClient
from datetime import datetime, timedelta


@pytest.mark.integration
async def test_update_trade_success(client: AsyncClient):
    register_data = {"email": "updatetrade@example.com", "password": "SecurePass123"}
    await client.post("/api/v1/auth/register", json=register_data)
    login_response = await client.post("/api/v1/auth/login", json=register_data)
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    account_data = {
        "name": "Update Trade Account",
        "broker": "BINANCE",
        "initial_balance": "10000.0000",
        "currency": "USD"
    }
    account_response = await client.post("/api/v1/accounts/", json=account_data, headers=headers)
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
    
    create_response = await client.post("/api/v1/trades/", json=trade_data, headers=headers)
    trade_id = create_response.json()["id"]
    
    update_data = {"gross_pnl": "150.0000"}
    
    response = await client.put(f"/api/v1/trades/{trade_id}", json=update_data, headers=headers)
    
    assert response.status_code == 200
    data = response.json()
    assert data["gross_pnl"] == "150.0000"
    assert data["net_pnl"] == "140.0000"


@pytest.mark.integration
async def test_delete_trade_success(client: AsyncClient):
    register_data = {"email": "deletetrade@example.com", "password": "SecurePass123"}
    await client.post("/api/v1/auth/register", json=register_data)
    login_response = await client.post("/api/v1/auth/login", json=register_data)
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    account_data = {
        "name": "Delete Trade Account",
        "broker": "BYBIT",
        "initial_balance": "5000.0000",
        "currency": "USD"
    }
    account_response = await client.post("/api/v1/accounts/", json=account_data, headers=headers)
    account_id = account_response.json()["id"]
    
    now = datetime.utcnow()
    trade_data = {
        "account_id": account_id,
        "ticker": "ETHUSDT",
        "timeframe": "H1",
        "direction": "SHORT",
        "entry_price": "3000.00000000",
        "exit_price": "2950.00000000",
        "quantity": "1.00000000",
        "gross_pnl": "50.0000",
        "commission": "5.0000",
        "entry_at": now.isoformat(),
        "exit_at": (now + timedelta(hours=2)).isoformat()
    }
    
    create_response = await client.post("/api/v1/trades/", json=trade_data, headers=headers)
    trade_id = create_response.json()["id"]
    
    response = await client.delete(f"/api/v1/trades/{trade_id}", headers=headers)
    
    assert response.status_code == 204


@pytest.mark.integration
async def test_get_trade_by_id_with_strategy(client: AsyncClient):
    register_data = {"email": "tradewithstrategy@example.com", "password": "SecurePass123"}
    await client.post("/api/v1/auth/register", json=register_data)
    login_response = await client.post("/api/v1/auth/login", json=register_data)
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    account_data = {
        "name": "Strategy Trade Account",
        "broker": "MT4",
        "initial_balance": "8000.0000",
        "currency": "EUR"
    }
    account_response = await client.post("/api/v1/accounts/", json=account_data, headers=headers)
    account_id = account_response.json()["id"]
    
    strategy_data = {"name": "Momentum Strategy", "description": "Follow the trend"}
    strategy_response = await client.post("/api/v1/strategies/", json=strategy_data, headers=headers)
    strategy_id = strategy_response.json()["id"]
    
    now = datetime.utcnow()
    trade_data = {
        "account_id": account_id,
        "strategy_id": strategy_id,
        "ticker": "GBPUSD",
        "timeframe": "H4",
        "direction": "LONG",
        "entry_price": "1.25000000",
        "exit_price": "1.26000000",
        "quantity": "1000.00000000",
        "gross_pnl": "100.0000",
        "commission": "2.0000",
        "entry_at": now.isoformat(),
        "exit_at": (now + timedelta(hours=4)).isoformat()
    }
    
    create_response = await client.post("/api/v1/trades/", json=trade_data, headers=headers)
    trade_id = create_response.json()["id"]
    
    response = await client.get(f"/api/v1/trades/{trade_id}", headers=headers)
    
    assert response.status_code == 200
    data = response.json()
    assert data["strategy_id"] == strategy_id


@pytest.mark.integration
async def test_filter_trades_by_ticker(client: AsyncClient):
    register_data = {"email": "filtertrades@example.com", "password": "SecurePass123"}
    await client.post("/api/v1/auth/register", json=register_data)
    login_response = await client.post("/api/v1/auth/login", json=register_data)
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    account_data = {
        "name": "Filter Account",
        "broker": "BINANCE",
        "initial_balance": "10000.0000",
        "currency": "USD"
    }
    account_response = await client.post("/api/v1/accounts/", json=account_data, headers=headers)
    account_id = account_response.json()["id"]
    
    now = datetime.utcnow()
    
    trade1 = {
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
    
    trade2 = {
        "account_id": account_id,
        "ticker": "ETHUSDT",
        "timeframe": "M5",
        "direction": "SHORT",
        "entry_price": "3000.00000000",
        "exit_price": "2950.00000000",
        "quantity": "1.00000000",
        "gross_pnl": "50.0000",
        "commission": "5.0000",
        "entry_at": (now + timedelta(hours=2)).isoformat(),
        "exit_at": (now + timedelta(hours=3)).isoformat()
    }
    
    await client.post("/api/v1/trades/", json=trade1, headers=headers)
    await client.post("/api/v1/trades/", json=trade2, headers=headers)
    
    response = await client.get(f"/api/v1/trades/?account_id={account_id}&ticker=BTCUSDT", headers=headers)
    
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["ticker"] == "BTCUSDT"


@pytest.mark.integration
async def test_trades_pagination(client: AsyncClient):
    register_data = {"email": "paginationtrades@example.com", "password": "SecurePass123"}
    await client.post("/api/v1/auth/register", json=register_data)
    login_response = await client.post("/api/v1/auth/login", json=register_data)
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    account_data = {
        "name": "Pagination Account",
        "broker": "BINANCE",
        "initial_balance": "10000.0000",
        "currency": "USD"
    }
    account_response = await client.post("/api/v1/accounts/", json=account_data, headers=headers)
    account_id = account_response.json()["id"]
    
    now = datetime.utcnow()
    
    for i in range(5):
        trade_data = {
            "account_id": account_id,
            "ticker": f"PAIR{i}USDT",
            "timeframe": "M5",
            "direction": "LONG",
            "entry_price": f"{50000 + i}.00000000",
            "exit_price": f"{51000 + i}.00000000",
            "quantity": "0.10000000",
            "gross_pnl": "100.0000",
            "commission": "10.0000",
            "entry_at": (now + timedelta(hours=i)).isoformat(),
            "exit_at": (now + timedelta(hours=i+1)).isoformat()
        }
        await client.post("/api/v1/trades/", json=trade_data, headers=headers)
    
    response = await client.get(f"/api/v1/trades/?account_id={account_id}&limit=2&offset=0", headers=headers)
    
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 5
    assert len(data["items"]) == 2