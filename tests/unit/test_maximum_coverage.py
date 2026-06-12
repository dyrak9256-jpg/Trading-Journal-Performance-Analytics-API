import pytest
import pandas as pd
from io import BytesIO
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi import HTTPException, UploadFile

from app.database import get_async_session, init_db, dispose_db
from app.dependencies.database import get_db
from app.services.parsers import ParserFactory, BinanceParser, BybitParser
from app.routers.analytics import get_analytics_dashboard
from app.routers.trades import (
    create_new_trade,
    list_trades,
    get_trade,
    update_existing_trade,
    delete_existing_trade,
    upload_trades_csv,
)
from app.schemas.trade import TradeCreate, TradeUpdate

# Фикстура для фейкового пользователя
@pytest.fixture
def mock_user():
    user = MagicMock()
    user.id = 1
    return user

# ==============================================================================
# 1. МАКСИМАЛЬНОЕ ПОКРЫТИЕ: app/database.py & app/dependencies/database.py
# ==============================================================================

@pytest.mark.asyncio
async def test_database_sessions_success_and_exceptions():
    # Проверяем успешный путь get_async_session
    mock_session = AsyncMock()
    with patch("app.database.AsyncSessionLocal", return_value=mock_session):
        mock_session.__aenter__.return_value = mock_session
        gen = get_async_session()
        assert await gen.__anext__() == mock_session
        with pytest.raises(StopAsyncIteration):
            await gen.__anext__()
        mock_session.close.assert_awaited_once()

    # Проверяем ошибку и rollback в get_async_session
    mock_session_err = AsyncMock()
    with patch("app.database.AsyncSessionLocal", return_value=mock_session_err):
        mock_session_err.__aenter__.return_value = mock_session_err
        gen = get_async_session()
        await gen.__anext__()
        with pytest.raises(RuntimeError):
            await gen.athrow(RuntimeError("Session Crash"))
        mock_session_err.rollback.assert_awaited_once()

    # Проверяем ошибку и rollback в app/dependencies/database.py (get_db)
    mock_dep_session = AsyncMock()
    with patch("app.dependencies.database.AsyncSessionLocal", return_value=mock_dep_session):
        mock_dep_session.__aenter__.return_value = mock_dep_session
        gen = get_db()
        await gen.__anext__()
        with pytest.raises(RuntimeError):
            await gen.athrow(RuntimeError("Dependency Crash"))
        mock_dep_session.rollback.assert_awaited_once()


@pytest.mark.asyncio
async def test_db_init_and_dispose():
    with patch("app.database.engine") as mock_engine:
        mock_conn = AsyncMock()
        mock_engine.begin.return_value.__aenter__.return_value = mock_conn
        mock_engine.dispose = AsyncMock()

        await init_db()
        await dispose_db()
        
        mock_engine.begin.assert_called_once()
        mock_engine.dispose.assert_awaited_once()


# ==============================================================================
# 2. МАКСИМАЛЬНОЕ ПОКРЫТИЕ: app/services/parsers.py
# ==============================================================================

@pytest.mark.asyncio
async def test_parser_factory_routing():
    # Тест на неподдерживаемого брокера (ветка else в фабрике)
    with pytest.raises(HTTPException) as exc:
        await ParserFactory.parse(b"data", "UNKNOWN_BROKER")
    assert exc.value.status_code == 400
    assert "not implemented" in exc.value.detail

    # Проверка, что фабрика приводит к upper() и вызывает нужный парсер
    with patch("app.services.parsers.BinanceParser.parse", return_value=[]) as mock_binance:
        await ParserFactory.parse(b"data", "binance")
        mock_binance.assert_awaited_once_with(b"data")

    with patch("app.services.parsers.BybitParser.parse", return_value=[]) as mock_bybit:
        await ParserFactory.parse(b"data", "bybit")
        mock_bybit.assert_awaited_once_with(b"data")


@pytest.mark.asyncio
async def test_binance_parser_edge_cases():

    with pytest.raises(HTTPException) as exc:
        await BinanceParser.parse(b"\"unclosed quote,1,2,3")
    assert exc.value.status_code == 400


    invalid_csv = b"Symbol,Side\nBTCUSDT,BUY"
    with pytest.raises(HTTPException) as exc:
        await BinanceParser.parse(invalid_csv)
    assert "Missing required columns" in exc.value.detail


    empty_csv = b"Symbol,Side,Realized Profit,Time\n,,,"
    with pytest.raises(HTTPException) as exc:
        await BinanceParser.parse(empty_csv)
    assert "contains no valid data" in exc.value.detail

    mixed_csv = (
        "Symbol,Side,Realized Profit,Time,Price,Qty,Commission\n"
        "BTCUSDT,BUY,0,2026-01-01 10:00:00,50000,1,1\n"                     
        "BTCUSDT,BUY,0,2026-01-01 12:00:00,0,1,1\n"                        
        "BTCUSDT,BUY,0,2026-01-01 12:00:00,50000,0,1\n"                        
        "BTCUSDT,BUY,0,2026-01-01 15:00:00,TEXT_INSTEAD_OF_FLOAT,1,1\n"       
    )
    result = await BinanceParser.parse(mixed_csv.encode("utf-8"))
    assert len(result) == 1 
    assert result[0]["ticker"] == "BTCUSDT"
    assert result[0]["direction"] == "LONG"


    bad_rows_csv = (
        "Symbol,Side,Realized Profit,Time,Price,Qty\n"
        "BTCUSDT,BUY,0,2026-01-01 10:00:00,0,1\n"
    )
    with pytest.raises(HTTPException) as exc:
        await BinanceParser.parse(bad_rows_csv.encode("utf-8"))
    assert "No valid trades found" in exc.value.detail


@pytest.mark.asyncio
async def test_bybit_parser_edge_cases():
    # 1. Битый CSV
    with pytest.raises(HTTPException) as exc:
        await BybitParser.parse(b"\"unclosed quote")
    assert exc.value.status_code == 400

    # 2. Пропущенные колонки
    with pytest.raises(HTTPException) as exc:
        await BybitParser.parse(b"symbol,side\n")
    assert "Missing required columns" in exc.value.detail

    # 3. Пустой после дропа
    with pytest.raises(HTTPException) as exc:
        await BybitParser.parse(b"symbol,side,closedPnl,createdTime,updatedTime\n,,,,")
    assert "contains no valid data" in exc.value.detail

    # 4. Пропуск некорректных строк внутри Bybit iterrows (entry_price <= 0, qty <= 0, times, TypeError)
    bybit_mixed = (
        "symbol,side,closedPnl,createdTime,updatedTime,avgEntryPrice,qty,execFee\n"
        "ETHUSDT,Sell,50,1767225600000,1767229200000,3000,0.5,0.05\n"  # Валидный SHORT (created < updated)
        "ETHUSDT,Buy,0,1767225600000,1767229200000,0,0.5,0.05\n"       # entry <= 0 -> skip
        "ETHUSDT,Buy,0,1767225600000,1767229200000,3000,0,0.05\n"      # qty <= 0 -> skip
        "ETHUSDT,Buy,0,1767229200000,1767225600000,3000,0.5,0.05\n"    # exit <= entry -> skip
        "ETHUSDT,Buy,0,1767225600000,1767229200000,ERROR,0.5,0.05\n"   # ValueError -> skip
    )
    result = await BybitParser.parse(bybit_mixed.encode("utf-8"))
    assert len(result) == 1
    assert result[0]["direction"] == "SHORT"
    assert result[0]["ticker"] == "ETHUSDT"

    # 5. Нет валидных сделок в конце
    bybit_bad = "symbol,side,closedPnl,createdTime,updatedTime,avgEntryPrice,qty\nETHUSDT,Buy,0,1,2,0,1\n"
    with pytest.raises(HTTPException) as exc:
        await BybitParser.parse(bybit_bad.encode("utf-8"))
    assert "No valid trades found" in exc.value.detail


# ==============================================================================
# 3. МАКСИМАЛЬНОЕ ПОКРЫТИЕ: app/routers/analytics.py
# ==============================================================================

@pytest.mark.asyncio
async def test_analytics_router_endpoint(mock_user):
    mock_db = AsyncMock()
    with patch("app.routers.analytics.calculate_analytics", return_value={"mock": "data"}) as mock_engine:
        res = await get_analytics_dashboard(account_id=5, db=mock_db, current_user=mock_user)
        assert res == {"mock": "data"}
        mock_engine.assert_awaited_once_with(mock_db, 5, mock_user)


# ==============================================================================
# 4. МАКСИМАЛЬНОЕ ПОКРЫТИЕ: app/routers/trades.py
# ==============================================================================

@pytest.mark.asyncio
async def test_trades_router_endpoints(mock_user):
    mock_db = AsyncMock()

    # POST /
    trade_create = MagicMock(spec=TradeCreate)
    with patch("app.routers.trades.create_trade", return_value={"id": 1}) as m:
        assert await create_new_trade(trade_create, mock_db, mock_user) == {"id": 1}
        m.assert_awaited_once_with(mock_db, trade_create, mock_user)

    # GET /
    with patch("app.routers.trades.get_trades", return_value=[]) as m:
        assert await list_trades(account_id=2, db=mock_db, current_user=mock_user) == []
        m.assert_awaited_once()

    # GET /{trade_id}
    with patch("app.routers.trades.get_trade_by_id", return_value={"id": 10}) as m:
        assert await get_trade(10, mock_db, mock_user) == {"id": 10}
        m.assert_awaited_once_with(mock_db, 10, mock_user)

    # PUT /{trade_id}
    trade_update = MagicMock(spec=TradeUpdate)
    with patch("app.routers.trades.update_trade", return_value={"updated": True}) as m:
        assert await update_existing_trade(10, trade_update, mock_db, mock_user) == {"updated": True}
        m.assert_awaited_once_with(mock_db, 10, trade_update, mock_user)

    # DELETE /{trade_id}
    with patch("app.routers.trades.delete_trade") as m:
        await delete_existing_trade(10, mock_db, mock_user)
        m.assert_awaited_once_with(mock_db, 10, mock_user)

    # POST /upload (Проверяем чтение UploadFile на 100%)
    mock_upload = AsyncMock(spec=UploadFile)
    mock_upload.filename = "bybit.csv"
    mock_upload.read.return_value = b"raw_bytes"
    
    with patch.object(ParserFactory, "parse", return_value=[{"ticker": "BTC"}]) as m_parse, \
         patch("app.routers.trades.bulk_create_trades", return_value=1) as m_bulk:
         
        res = await upload_trades_csv(account_id=1, broker="BYBIT", file=mock_upload, db=mock_db, current_user=mock_user)
        assert res["imported_count"] == 1
        m_parse.assert_awaited_once_with(b"raw_bytes", "BYBIT")