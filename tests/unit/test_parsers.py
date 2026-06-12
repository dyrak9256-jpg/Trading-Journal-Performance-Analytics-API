# tests/unit/test_parsers.py
import pytest
from io import BytesIO
from app.services.parsers import BinanceParser


@pytest.mark.asyncio
async def test_binance_parser_valid_csv():
    csv_content = b"""Symbol,Side,Price,Qty,Realized Profit,Commission,Time
BTCUSDT,BUY,50000,0.1,0,10,2024-01-01 10:00:00
BTCUSDT,SELL,51000,0.1,100,10,2024-01-01 11:00:00
"""
    
    result = await BinanceParser.parse(csv_content)
    
    assert len(result) == 1
    assert result[0]["ticker"] == "BTCUSDT"
    assert result[0]["direction"] == "LONG"
    assert result[0]["entry_price"] == 50000
    assert result[0]["exit_price"] == 51000
    assert result[0]["gross_pnl"] == 100
    assert result[0]["commission"] == 20


@pytest.mark.asyncio
async def test_binance_parser_missing_columns():
    csv_content = b"""Symbol,Side
BTCUSDT,BUY
"""
    
    from fastapi import HTTPException
    
    with pytest.raises(HTTPException) as exc_info:
        await BinanceParser.parse(csv_content)
    
    assert exc_info.value.status_code == 400
    assert "Missing required columns" in exc_info.value.detail


@pytest.mark.asyncio
async def test_binance_parser_invalid_csv():
    csv_content = b"not a valid csv"
    
    from fastapi import HTTPException
    
    with pytest.raises(HTTPException) as exc_info:
        await BinanceParser.parse(csv_content)
    
    assert exc_info.value.status_code == 400