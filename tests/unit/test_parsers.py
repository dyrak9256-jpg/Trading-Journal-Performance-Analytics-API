import pytest
from io import BytesIO
from app.services.parsers import BinanceParser
from fastapi import HTTPException


def test_binance_parser_valid_csv():
    csv_content = b"Symbol,Side,Price,Qty,Realized Profit,Commission,Time\nBTCUSDT,BUY,50000.0,0.01,100.0,0.5,2024-01-01 10:00:00"
    
    trades = BinanceParser.parse(csv_content)
    
    assert len(trades) == 1
    assert trades[0]["ticker"] == "BTCUSDT"
    assert trades[0]["direction"] == "LONG"
    assert trades[0]["entry_price"] == 50000.0


def test_binance_parser_missing_columns():
    csv_content = b"Symbol,Side,Price\nBTCUSDT,BUY,50000.0"
    
    with pytest.raises(HTTPException) as exc_info:
        BinanceParser.parse(csv_content)
    
    assert exc_info.value.status_code == 400
    assert "Missing required columns" in exc_info.value.detail


def test_binance_parser_empty_file():
    csv_content = b"Symbol,Side,Price,Qty,Realized Profit,Time\n"
    
    with pytest.raises(HTTPException) as exc_info:
        BinanceParser.parse(csv_content)
    
    assert exc_info.value.status_code == 400