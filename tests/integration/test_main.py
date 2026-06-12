import importlib
import sys
from unittest.mock import patch, AsyncMock, MagicMock
import pytest
from fastapi.testclient import TestClient
from app.dependencies.database import get_db
from app.main import app


def test_root_endpoint():
    """Тестируем корневой эндпоинт приложения (проверяем реальный ответ из логов)"""
    with patch("app.main.engine") as mock_engine:
        mock_conn = AsyncMock()
        mock_engine.begin.return_value.__aenter__.return_value = mock_conn
        
        with TestClient(app) as sync_client:
            response = sync_client.get("/")
            assert response.status_code == 200
            data = response.json()
            assert "Trading Journal API is running" in data.get("message", "")


@pytest.mark.anyio
async def test_health_check_success(client):
    """Тестируем успешный хелсчек с подменой зависимости базы данных"""
    mock_result = MagicMock()
    mock_result.scalar.return_value = 1
    
    mock_db = AsyncMock()
    mock_db.execute.return_value = mock_result
    
    with patch("app.main.engine"):
        app.dependency_overrides[get_db] = lambda: mock_db
        try:
            response = await client.get("/health")
            
            assert response.status_code == 200
            assert response.json()["status"] == "healthy"
            assert response.json()["database"] == "connected"
        finally:
            app.dependency_overrides.clear()


def test_health_check_failure():
    """Тестируем поведение хелсчека, если БД упала"""
    mock_db_failed = AsyncMock()
    mock_db_failed.execute.side_effect = Exception("Database connection failed")
    
    with patch("app.main.engine"):
        app.dependency_overrides[get_db] = lambda: mock_db_failed
        try:
            with TestClient(app) as sync_client:
                response = sync_client.get("/health")
                assert response.status_code == 500
        finally:
            app.dependency_overrides.clear()


def test_lifespan_database_failure():
    """Проверяем, что падение БД в lifespan перехватывается и логируется"""
    with patch("app.main.engine") as mock_engine, \
         patch("app.main.logger.error") as mock_log_error:
        
        mock_engine.begin.return_value.__aenter__.side_effect = Exception("Connection error")
        
        with pytest.raises(Exception):
            with TestClient(app):
                pass
            
        assert mock_log_error.called


def test_main_block_execution():
    """Тестируем выполнение блока if __name__ == '__main__'"""
    sys.modules.pop("app.main", None)
    
    with patch("uvicorn.run") as mock_run:
        with patch.object(sys, "argv", ["main.py"]):
            with open("app/main.py", "r", encoding="utf-8") as f:
                source_code = f.read()
            
            global_namespace = {
                "__name__": "__main__",
                "__file__": "app/main.py"
            }
            
            exec(source_code, global_namespace)
            
            assert mock_run.called