import logging
import pandas as pd
from io import BytesIO
from fastapi import HTTPException, status

logger = logging.getLogger(__name__)


class ParserFactory:
    @staticmethod
    def parse(file_bytes: bytes, broker: str) -> list[dict]:
        logger.info(f"Parsing CSV for broker: {broker}")
        
        if broker.upper() == "BINANCE":
            return BinanceParser.parse(file_bytes)
        elif broker.upper() == "BYBIT":
            return BybitParser.parse(file_bytes)
        else:
            logger.error(f"Unsupported broker: {broker}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Parser for broker {broker} not implemented"
            )


class BinanceParser:
    @staticmethod
    def parse(file_bytes: bytes) -> list[dict]:
        logger.info("Starting Binance CSV parsing")
        
        try:
            df = pd.read_csv(BytesIO(file_bytes))
            logger.debug(f"CSV loaded successfully: {len(df)} rows")
        except Exception as e:
            logger.error(f"Failed to read CSV file: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to read CSV file: {str(e)}"
            )
        
        required_columns = ["Symbol", "Side", "Realized Profit", "Time"]
        missing_columns = [col for col in required_columns if col not in df.columns]
        
        if missing_columns:
            logger.error(f"Missing required columns: {missing_columns}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Missing required columns: {', '.join(missing_columns)}"
            )
        
        df = df.dropna(subset=required_columns)
        df = df.sort_values("Time")
        
        logger.debug(f"Processing {len(df)} valid rows after cleanup")
        
        trades = []
        grouped = df.groupby(["Symbol", "Side"])
        
        for (symbol, side), group in grouped:
            for i in range(0, len(group), 2):
                if i + 1 < len(group):
                    entry = group.iloc[i]
                    exit_trade = group.iloc[i + 1]
                    
                    try:
                        entry_price = float(entry.get("Price", 0))
                        exit_price = float(exit_trade.get("Price", entry_price))
                        
                        if entry_price == 0:
                            logger.warning(f"Skipping trade with zero entry price: {symbol}")
                            continue
                        
                        trades.append({
                            "ticker": str(symbol).upper(),
                            "direction": "LONG" if side.upper() in ["BUY", "LONG"] else "SHORT",
                            "entry_price": entry_price,
                            "exit_price": exit_price,
                            "quantity": float(entry.get("Qty", entry.get("Quantity", 0))),
                            "gross_pnl": float(entry.get("Realized Profit", 0)),
                            "commission": float(entry.get("Commission", entry.get("Fee", 0))),
                            "timeframe": "M5",
                            "entry_at": pd.to_datetime(entry["Time"]),
                            "exit_at": pd.to_datetime(exit_trade["Time"])
                        })
                        
                    except (ValueError, KeyError) as e:
                        logger.warning(f"Failed to parse trade row: {str(e)}")
                        continue
        
        if not trades:
            logger.error("No valid trades found in CSV file")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No valid trades found in CSV file"
            )
        
        logger.info(f"Successfully parsed {len(trades)} trades from Binance CSV")
        return trades


class BybitParser:
    @staticmethod
    def parse(file_bytes: bytes) -> list[dict]:
        logger.warning("Bybit parser called but not implemented")
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Bybit parser not implemented yet"
        )