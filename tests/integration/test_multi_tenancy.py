import pytest
from httpx import AsyncClient


async def create_user_and_login(client: AsyncClient, email: str, password: str) -> str:
    await client.post("/api/v1/auth/register", json={"email": email, "password": password})
    login_response = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    return login_response.json()["access_token"]


@pytest.mark.asyncio
async def test_account_access_control(client: AsyncClient):
    token_user1 = await create_user_and_login(client, "user1@example.com", "password123")
    token_user2 = await create_user_and_login(client, "user2@example.com", "password123")
    
    headers_user1 = {"Authorization": f"Bearer {token_user1}"}
    headers_user2 = {"Authorization": f"Bearer {token_user2}"}
    
    account_data = {
        "name": "User1 Account",
        "broker": "BINANCE",
        "initial_balance": "10000.0000",
        "currency": "USD"
    }
    
    create_response = await client.post("/api/v1/accounts/", json=account_data, headers=headers_user1)
    assert create_response.status_code == 201
    account_id = create_response.json()["id"]
    
    forbidden_response = await client.get(f"/api/v1/accounts/{account_id}", headers=headers_user2)
    assert forbidden_response.status_code == 403
    assert "Access denied" in forbidden_response.json()["detail"]


@pytest.mark.asyncio
async def test_trade_access_control(client: AsyncClient):
    token_user1 = await create_user_and_login(client, "trader1@example.com", "password123")
    token_user2 = await create_user_and_login(client, "trader2@example.com", "password123")
    
    headers_user1 = {"Authorization": f"Bearer {token_user1}"}
    headers_user2 = {"Authorization": f"Bearer {token_user2}"}
    
    account_response = await client.post(
        "/api/v1/accounts/",
        json={"name": "Test Account", "broker": "BINANCE", "initial_balance": "5000.0000"},
        headers=headers_user1
    )
    account_id = account_response.json()["id"]
    
    trade_data = {
        "account_id": account_id,
        "ticker": "BTCUSDT",
        "timeframe": "H1",
        "direction": "LONG",
        "entry_price": "50000.0000",
        "exit_price": "51000.0000",
        "quantity": "0.1",
        "gross_pnl": "100.0000",
        "commission": "5.0000",
        "entry_at": "2024-01-01T10:00:00Z",
        "exit_at": "2024-01-01T12:00:00Z"
    }
    
    create_trade_response = await client.post("/api/v1/trades/", json=trade_data, headers=headers_user1)
    assert create_trade_response.status_code == 201
    
    forbidden_trades_response = await client.get(f"/api/v1/trades/?account_id={account_id}", headers=headers_user2)
    assert forbidden_trades_response.status_code == 403