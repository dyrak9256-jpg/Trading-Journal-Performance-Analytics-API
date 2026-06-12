# tests/integration/test_strategies_service.py
import pytest
from httpx import AsyncClient


@pytest.mark.integration
async def test_create_strategy_success(client: AsyncClient):
    register_data = {"email": "strategytest@example.com", "password": "SecurePass123"}
    await client.post("/api/v1/auth/register", json=register_data)
    login_response = await client.post("/api/v1/auth/login", json=register_data)
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    strategy_data = {
        "name": "Scalping Strategy",
        "description": "Quick trades on 1-minute chart"
    }
    
    response = await client.post("/api/v1/strategies/", json=strategy_data, headers=headers)
    
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Scalping Strategy"
    assert data["description"] == "Quick trades on 1-minute chart"


@pytest.mark.integration
async def test_get_user_strategies(client: AsyncClient):
    register_data = {"email": "liststrategies@example.com", "password": "SecurePass123"}
    await client.post("/api/v1/auth/register", json=register_data)
    login_response = await client.post("/api/v1/auth/login", json=register_data)
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    strategy1 = {"name": "Strategy 1", "description": "Description 1"}
    strategy2 = {"name": "Strategy 2", "description": "Description 2"}
    
    await client.post("/api/v1/strategies/", json=strategy1, headers=headers)
    await client.post("/api/v1/strategies/", json=strategy2, headers=headers)
    
    response = await client.get("/api/v1/strategies/", headers=headers)
    
    assert response.status_code == 200
    strategies = response.json()
    assert len(strategies) == 2


@pytest.mark.integration
async def test_get_strategy_by_id(client: AsyncClient):
    register_data = {"email": "getstrategy@example.com", "password": "SecurePass123"}
    await client.post("/api/v1/auth/register", json=register_data)
    login_response = await client.post("/api/v1/auth/login", json=register_data)
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    strategy_data = {"name": "Test Strategy", "description": "Test Description"}
    
    create_response = await client.post("/api/v1/strategies/", json=strategy_data, headers=headers)
    strategy_id = create_response.json()["id"]
    
    response = await client.get(f"/api/v1/strategies/{strategy_id}", headers=headers)
    
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == strategy_id
    assert data["name"] == "Test Strategy"


@pytest.mark.integration
async def test_update_strategy(client: AsyncClient):
    register_data = {"email": "updatestrategy@example.com", "password": "SecurePass123"}
    await client.post("/api/v1/auth/register", json=register_data)
    login_response = await client.post("/api/v1/auth/login", json=register_data)
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    strategy_data = {"name": "Original Strategy", "description": "Original"}
    
    create_response = await client.post("/api/v1/strategies/", json=strategy_data, headers=headers)
    strategy_id = create_response.json()["id"]
    
    update_data = {"description": "Updated Description"}
    
    response = await client.put(f"/api/v1/strategies/{strategy_id}", json=update_data, headers=headers)
    
    assert response.status_code == 200
    data = response.json()
    assert data["description"] == "Updated Description"
    assert data["name"] == "Original Strategy"


@pytest.mark.integration
async def test_delete_strategy(client: AsyncClient):
    register_data = {"email": "deletestrategy@example.com", "password": "SecurePass123"}
    await client.post("/api/v1/auth/register", json=register_data)
    login_response = await client.post("/api/v1/auth/login", json=register_data)
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    strategy_data = {"name": "To Delete", "description": "Will be deleted"}
    
    create_response = await client.post("/api/v1/strategies/", json=strategy_data, headers=headers)
    strategy_id = create_response.json()["id"]
    
    response = await client.delete(f"/api/v1/strategies/{strategy_id}", headers=headers)
    
    assert response.status_code == 204
    
    get_response = await client.get(f"/api/v1/strategies/{strategy_id}", headers=headers)
    assert get_response.status_code == 404


@pytest.mark.integration
async def test_cannot_access_other_user_strategy(client: AsyncClient):
    user1_data = {"email": "user1strategy@example.com", "password": "SecurePass123"}
    user2_data = {"email": "user2strategy@example.com", "password": "SecurePass123"}
    
    await client.post("/api/v1/auth/register", json=user1_data)
    await client.post("/api/v1/auth/register", json=user2_data)
    
    login1 = await client.post("/api/v1/auth/login", json=user1_data)
    login2 = await client.post("/api/v1/auth/login", json=user2_data)
    
    token1 = login1.json()["access_token"]
    token2 = login2.json()["access_token"]
    
    headers1 = {"Authorization": f"Bearer {token1}"}
    headers2 = {"Authorization": f"Bearer {token2}"}
    
    strategy_data = {"name": "User 1 Strategy", "description": "Private"}
    
    create_response = await client.post("/api/v1/strategies/", json=strategy_data, headers=headers1)
    strategy_id = create_response.json()["id"]
    
    response = await client.get(f"/api/v1/strategies/{strategy_id}", headers=headers2)
    
    assert response.status_code == 403