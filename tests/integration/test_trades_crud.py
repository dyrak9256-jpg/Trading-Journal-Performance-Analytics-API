import pytest
from httpx import AsyncClient
from datetime import datetime


async def setup_user_and_account(client: AsyncClient):
    await client.post("/api/v1/auth/register", json={"email": "trader@example.com", "password": "password123"})
    login_response = await client.post("/api/v1/auth/login", json={"email": "trader@example.com", "password": "password123"})
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    account_response = await client.post(
        "/api/v1/accounts/",
        json={"name": "Trading Account", "broker": "BINANCE", "initial_balance": "10000.0000"},
        headers=headers
    )
    account_id = account_response.json()["id"]
    
    return headers, account_id


@pytest.mark.asyncio
async def test_create_trade(client: AsyncClient):
    headers, account_id = await setup_user_and_account(client)
    
    trade_data = {
        "account_id": account_id,
        "ticker": "ETHUSDT",
        "timeframe": "M15",
        "direction": "SHORT",
        "entry_price": "3000.0000",
        "exit_price": "2950.0000",
        "quantity": "1.0",
        "gross_pnl": "50.0000",
        "commission": "2.5000",
        "entry_at": "2024-01-01T14:00:00Z",
        "exit_at": "2024-01-01T15:00:00Z"
    }
    
    response = await client.post("/api/v1/trades/", json=trade_data, headers=headers)
    assert response.status_code == 201
    assert response.json()["ticker"] == "ETHUSDT"
    assert float(response.json()["net_pnl"]) == 47.5


@pytest.mark.asyncio
async def test_list_trades_with_filters(client: AsyncClient):
    headers, account_id = await setup_user_and_account(client)
    
    trades = [
        {"ticker": "BTCUSDT", "timeframe": "H1", "net_pnl": 100},
        {"ticker": "ETHUSDT", "timeframe": "H4", "net_pnl": -50},
        {"ticker": "BTCUSDT", "timeframe": "M5", "net_pnl": 75}
    ]
    
    for trade in trades:
        await client.post("/api/v1/trades/", json={
            "account_id": account_id,
            "ticker": trade["ticker"],
            "timeframe": trade["timeframe"],
            "direction": "LONG",
            "entry_price": "50000.0",
            "exit_price": "50100.0",
            "quantity": "0.1",
            "gross_pnl": str(trade["net_pnl"]),
            "commission": "0.0",
            "entry_at": "2024-01-01T10:00:00Z",
            "exit_at": "2024-01-01T11:00:00Z"
        }, headers=headers)
    
    response = await client.get(f"/api/v1/trades/?account_id={account_id}&ticker=BTCUSDT", headers=headers)
    assert response.status_code == 200
    assert response.json()["total"] == 2


@pytest.mark.asyncio
async def test_update_trade(client: AsyncClient):
    headers, account_id = await setup_user_and_account(client)
    
    create_response = await client.post("/api/v1/trades/", json={
        "account_id": account_id,
        "ticker": "BTCUSDT",
        "timeframe": "H1",
        "direction": "LONG",
        "entry_price": "50000.0",
        "exit_price": "51000.0",
        "quantity": "0.5",
        "gross_pnl": "500.0",
        "commission": "10.0",
        "entry_at": "2024-01-01T10:00:00Z",
        "exit_at": "2024-01-01T12:00:00Z"
    }, headers=headers)
    
    trade_id = create_response.json()["id"]
    
    update_response = await client.put(
        f"/api/v1/trades/{trade_id}",
        json={"gross_pnl": "600.0"},
        headers=headers
    )
    
    assert update_response.status_code == 200
    assert float(update_response.json()["net_pnl"]) == 590.0


@pytest.mark.asyncio
async def test_delete_trade(client: AsyncClient):
    headers, account_id = await setup_user_and_account(client)
    
    create_response = await client.post("/api/v1/trades/", json={
        "account_id": account_id,
        "ticker": "BTCUSDT",
        "timeframe": "H1",
        "direction": "LONG",
        "entry_price": "50000.0",
        "exit_price": "51000.0",
        "quantity": "0.5",
        "gross_pnl": "500.0",
        "commission": "10.0",
        "entry_at": "2024-01-01T10:00:00Z",
        "exit_at": "2024-01-01T12:00:00Z"
    }, headers=headers)
    
    trade_id = create_response.json()["id"]
    
    delete_response = await client.delete(f"/api/v1/trades/{trade_id}", headers=headers)
    assert delete_response.status_code == 204
    
    get_response = await client.get(f"/api/v1/trades/{trade_id}", headers=headers)
    assert get_response.status_code == 404