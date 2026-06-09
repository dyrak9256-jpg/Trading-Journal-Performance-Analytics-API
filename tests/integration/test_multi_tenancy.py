# tests/integration/test_multi_tenancy.py
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_user_cannot_access_other_user_account(client: AsyncClient):
    user1_data = {
        "email": "user1@example.com",
        "password": "SecurePass123"
    }
    user2_data = {
        "email": "user2@example.com",
        "password": "SecurePass123"
    }
    
    await client.post("/api/v1/auth/register", json=user1_data)
    await client.post("/api/v1/auth/register", json=user2_data)
    
    login1 = await client.post("/api/v1/auth/login", json=user1_data)
    login2 = await client.post("/api/v1/auth/login", json=user2_data)
    
    token1 = login1.json()["access_token"]
    token2 = login2.json()["access_token"]
    
    headers1 = {"Authorization": f"Bearer {token1}"}
    headers2 = {"Authorization": f"Bearer {token2}"}
    
    account_data = {
        "name": "User1 Account",
        "broker": "BINANCE",
        "initial_balance": "10000.0000",
        "currency": "USD"
    }
    
    account_response = await client.post(
        "/api/v1/accounts/",
        json=account_data,
        headers=headers1
    )
    account_id = account_response.json()["id"]
    
    response = await client.get(
        f"/api/v1/accounts/{account_id}",
        headers=headers2
    )
    
    assert response.status_code == 403
    assert "Access denied" in response.json()["detail"]


@pytest.mark.asyncio
async def test_user_cannot_access_other_user_trades(client: AsyncClient):
    from datetime import datetime, timedelta
    
    user1_data = {
        "email": "tradeuser1@example.com",
        "password": "SecurePass123"
    }
    user2_data = {
        "email": "tradeuser2@example.com",
        "password": "SecurePass123"
    }
    
    await client.post("/api/v1/auth/register", json=user1_data)
    await client.post("/api/v1/auth/register", json=user2_data)
    
    login1 = await client.post("/api/v1/auth/login", json=user1_data)
    login2 = await client.post("/api/v1/auth/login", json=user2_data)
    
    token1 = login1.json()["access_token"]
    token2 = login2.json()["access_token"]
    
    headers1 = {"Authorization": f"Bearer {token1}"}
    headers2 = {"Authorization": f"Bearer {token2}"}
    
    account_data = {
        "name": "User1 Account",
        "broker": "BINANCE",
        "initial_balance": "10000.0000",
        "currency": "USD"
    }
    account_response = await client.post(
        "/api/v1/accounts/",
        json=account_data,
        headers=headers1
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
    
    trade_response = await client.post(
        "/api/v1/trades/",
        json=trade_data,
        headers=headers1
    )
    trade_id = trade_response.json()["id"]
    
    response = await client.get(
        f"/api/v1/trades/{trade_id}",
        headers=headers2
    )
    
    assert response.status_code == 403
    assert "Access denied" in response.json()["detail"]