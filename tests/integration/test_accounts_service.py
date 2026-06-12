# tests/integration/test_accounts_service.py
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession


@pytest.mark.integration
async def test_create_account_success(client: AsyncClient):
    register_data = {"email": "accounttest@example.com", "password": "SecurePass123"}
    await client.post("/api/v1/auth/register", json=register_data)
    login_response = await client.post("/api/v1/auth/login", json=register_data)
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    account_data = {
        "name": "My Trading Account",
        "broker": "BINANCE",
        "initial_balance": "5000.0000",
        "currency": "USD"
    }
    
    response = await client.post("/api/v1/accounts/", json=account_data, headers=headers)
    
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "My Trading Account"
    assert data["broker"] == "BINANCE"
    assert data["initial_balance"] == "5000.0000"


@pytest.mark.integration
async def test_create_account_invalid_broker(client: AsyncClient):
    register_data = {"email": "invalidbroker@example.com", "password": "SecurePass123"}
    await client.post("/api/v1/auth/register", json=register_data)
    login_response = await client.post("/api/v1/auth/login", json=register_data)
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    account_data = {
        "name": "Invalid Broker Account",
        "broker": "INVALID_BROKER",
        "initial_balance": "5000.0000",
        "currency": "USD"
    }
    
    response = await client.post("/api/v1/accounts/", json=account_data, headers=headers)
    
    assert response.status_code == 422


@pytest.mark.integration
async def test_get_user_accounts(client: AsyncClient):
    register_data = {"email": "listaccounts@example.com", "password": "SecurePass123"}
    await client.post("/api/v1/auth/register", json=register_data)
    login_response = await client.post("/api/v1/auth/login", json=register_data)
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    account_data_1 = {
        "name": "Account 1",
        "broker": "BINANCE",
        "initial_balance": "1000.0000",
        "currency": "USD"
    }
    account_data_2 = {
        "name": "Account 2",
        "broker": "BYBIT",
        "initial_balance": "2000.0000",
        "currency": "EUR"
    }
    
    await client.post("/api/v1/accounts/", json=account_data_1, headers=headers)
    await client.post("/api/v1/accounts/", json=account_data_2, headers=headers)
    
    response = await client.get("/api/v1/accounts/", headers=headers)
    
    assert response.status_code == 200
    accounts = response.json()
    assert len(accounts) == 2


@pytest.mark.integration
async def test_get_account_by_id(client: AsyncClient):
    register_data = {"email": "getaccount@example.com", "password": "SecurePass123"}
    await client.post("/api/v1/auth/register", json=register_data)
    login_response = await client.post("/api/v1/auth/login", json=register_data)
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    account_data = {
        "name": "Test Account",
        "broker": "MT4",
        "initial_balance": "3000.0000",
        "currency": "USD"
    }
    
    create_response = await client.post("/api/v1/accounts/", json=account_data, headers=headers)
    account_id = create_response.json()["id"]
    
    response = await client.get(f"/api/v1/accounts/{account_id}", headers=headers)
    
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == account_id
    assert data["name"] == "Test Account"


@pytest.mark.integration
async def test_get_nonexistent_account(client: AsyncClient):
    register_data = {"email": "nonexistent@example.com", "password": "SecurePass123"}
    await client.post("/api/v1/auth/register", json=register_data)
    login_response = await client.post("/api/v1/auth/login", json=register_data)
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    response = await client.get("/api/v1/accounts/99999", headers=headers)
    
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


@pytest.mark.integration
async def test_update_account(client: AsyncClient):
    register_data = {"email": "updateaccount@example.com", "password": "SecurePass123"}
    await client.post("/api/v1/auth/register", json=register_data)
    login_response = await client.post("/api/v1/auth/login", json=register_data)
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    account_data = {
        "name": "Original Name",
        "broker": "BINANCE",
        "initial_balance": "1000.0000",
        "currency": "USD"
    }
    
    create_response = await client.post("/api/v1/accounts/", json=account_data, headers=headers)
    account_id = create_response.json()["id"]
    
    update_data = {"name": "Updated Name"}
    
    response = await client.put(f"/api/v1/accounts/{account_id}", json=update_data, headers=headers)
    
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Updated Name"
    assert data["broker"] == "BINANCE"


@pytest.mark.integration
async def test_delete_account(client: AsyncClient):
    register_data = {"email": "deleteaccount@example.com", "password": "SecurePass123"}
    await client.post("/api/v1/auth/register", json=register_data)
    login_response = await client.post("/api/v1/auth/login", json=register_data)
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    account_data = {
        "name": "To Delete",
        "broker": "MT5",
        "initial_balance": "500.0000",
        "currency": "USD"
    }
    
    create_response = await client.post("/api/v1/accounts/", json=account_data, headers=headers)
    account_id = create_response.json()["id"]
    
    response = await client.delete(f"/api/v1/accounts/{account_id}", headers=headers)
    
    assert response.status_code == 204
    
    get_response = await client.get(f"/api/v1/accounts/{account_id}", headers=headers)
    assert get_response.status_code == 404