import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_login_flow(client: AsyncClient):
    register_data = {
        "email": "testuser@example.com",
        "password": "securepassword123"
    }
    
    register_response = await client.post("/api/v1/auth/register", json=register_data)
    assert register_response.status_code == 201
    assert register_response.json()["email"] == register_data["email"]
    
    login_data = {
        "email": "testuser@example.com",
        "password": "securepassword123"
    }
    
    login_response = await client.post("/api/v1/auth/login", json=login_data)
    assert login_response.status_code == 200
    assert "access_token" in login_response.json()
    
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    me_response = await client.get("/api/v1/auth/me", headers=headers)
    assert me_response.status_code == 200
    assert me_response.json()["email"] == register_data["email"]


@pytest.mark.asyncio
async def test_duplicate_registration(client: AsyncClient):
    register_data = {
        "email": "duplicate@example.com",
        "password": "password123"
    }
    
    await client.post("/api/v1/auth/register", json=register_data)
    response = await client.post("/api/v1/auth/register", json=register_data)
    
    assert response.status_code == 400
    assert "already registered" in response.json()["detail"]


@pytest.mark.asyncio
async def test_invalid_credentials(client: AsyncClient):
    login_data = {
        "email": "nonexistent@example.com",
        "password": "wrongpassword"
    }
    
    response = await client.post("/api/v1/auth/login", json=login_data)
    assert response.status_code == 401