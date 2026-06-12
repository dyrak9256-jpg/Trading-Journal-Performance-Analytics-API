# app/services/parsers.py
import logging
import pandas as pd
from io import BytesIO
from fastapi import HTTPException, status
from datetime import datetime

logger = logging.getLogger(__name__)


class ParserFactory:
    @staticmethod
    async def parse(file_bytes: bytes, broker: str) -> list[dict]:
        logger.info(f"Parsing CSV for broker: {broker}")
        
        broker_upper = broker.upper()
        
        if broker_upper == "BINANCE":
            return await BinanceParser.parse(file_bytes)
        elif broker_upper == "BYBIT":
            return await BybitParser.parse(file_bytes)
        else:
            logger.error(f"Unsupported broker: {broker}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Parser for broker {broker} not implemented. Supported: BINANCE, BYBIT"
            )


class BinanceParser:
    @staticmethod
    async def parse(file_bytes: bytes) -> list[dict]:
        logger.info("Starting Binance CSV parsing")
        
        try:
            df = pd.read_csv(BytesIO(file_bytes))
            logger.debug(f"CSV loaded successfully: {len(df)} rows, columns: {list(df.columns)}")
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
                detail=f"Missing required columns: {', '.join(missing_columns)}. Required: {', '.join(required_columns)}"
            )
        
        df = df.dropna(subset=required_columns)
        
        if len(df) == 0:
            logger.error("CSV file contains no valid data after cleanup")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="CSV file contains no valid data"
            )
        
        df = df.sort_values("Time")
        
        logger.debug(f"Processing {len(df)} valid rows after cleanup")
        
        trades = []
        grouped = df.groupby(["Symbol"])
        
        for (symbol,), group in grouped:
            for i in range(0, len(group), 2):
                if i + 1 < len(group):
                    entry = group.iloc[i]
                    exit_trade = group.iloc[i + 1]
                    
                    try:
                        entry_price = float(entry.get("Price", entry.get("Entry Price", 0)))
                        exit_price = float(exit_trade.get("Price", exit_trade.get("Exit Price", entry_price)))
                        
                        if entry_price <= 0:
                            logger.warning(f"Skipping trade with invalid entry price: {symbol}")
                            continue
                        
                        quantity = float(entry.get("Qty", entry.get("Quantity", 0)))
                        if quantity <= 0:
                            logger.warning(f"Skipping trade with invalid quantity: {symbol}")
                            continue
                        
                        gross_pnl = float(exit_trade.get("Realized Profit", 0))
                        
                        entry_comm = abs(float(entry.get("Commission", entry.get("Fee", 0))))
                        exit_comm = abs(float(exit_trade.get("Commission", exit_trade.get("Fee", 0))))
                        commission = entry_comm + exit_comm
                        
                        entry_time = pd.to_datetime(entry["Time"])
                        exit_time = pd.to_datetime(exit_trade["Time"])
                        
                        if exit_time <= entry_time:
                            logger.warning(f"Skipping trade with invalid timestamps: {symbol}")
                            continue
                        
                        side = str(entry["Side"]).upper()
                        direction = "LONG" if side in ["BUY", "LONG"] else "SHORT"
                        
                        trades.append({
                            "ticker": str(symbol).upper().strip(),
                            "direction": direction,
                            "entry_price": entry_price,
                            "exit_price": exit_price,
                            "quantity": quantity,
                            "gross_pnl": gross_pnl,
                            "commission": commission,
                            "timeframe": "M5",
                            "entry_at": entry_time,
                            "exit_at": exit_time
                        })
                        
                    except (ValueError, KeyError, TypeError) as e:
                        logger.warning(f"Failed to parse trade row for {symbol}: {str(e)}")
                        continue
        
        if not trades:
            logger.error("No valid trades found in CSV file after processing")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No valid trades found in CSV file"
            )
        
        logger.info(f"Successfully parsed {len(trades)} trades from Binance CSV")
        return trades


class BybitParser:
    @staticmethod
    async def parse(file_bytes: bytes) -> list[dict]:
        logger.info("Starting Bybit CSV parsing")
        
        try:
            df = pd.read_csv(BytesIO(file_bytes))
            logger.debug(f"CSV loaded successfully: {len(df)} rows")
        except Exception as e:
            logger.error(f"Failed to read CSV file: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to read CSV file: {str(e)}"
            )
        
        required_columns = ["symbol", "side", "closedPnl", "createdTime", "updatedTime"]
        missing_columns = [col for col in required_columns if col not in df.columns]
        
        if missing_columns:
            logger.error(f"Missing required columns: {missing_columns}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Missing required columns: {', '.join(missing_columns)}"
            )
        
        df = df.dropna(subset=required_columns)
        
        if len(df) == 0:
            logger.error("CSV file contains no valid data")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="CSV file contains no valid data"
            )
        
        df = df.sort_values("createdTime")
        
        trades = []
        
        for _, row in df.iterrows():
            try:
                entry_price = float(row.get("avgEntryPrice", row.get("entryPrice", 0)))
                exit_price = float(row.get("avgExitPrice", row.get("exitPrice", entry_price)))
                
                if entry_price <= 0:
                    continue
                
                quantity = float(row.get("qty", row.get("size", 0)))
                if quantity <= 0:
                    continue
                
                gross_pnl = float(row.get("closedPnl", 0))
                commission = abs(float(row.get("execFee", row.get("tradingFee", 0))))
                
                entry_time = pd.to_datetime(row["createdTime"], unit='ms')
                exit_time = pd.to_datetime(row["updatedTime"], unit='ms')
                
                if exit_time <= entry_time:
                    continue
                
                trades.append({
                    "ticker": str(row["symbol"]).upper().strip(),
                    "direction": "LONG" if str(row["side"]).upper() == "BUY" else "SHORT",
                    "entry_price": entry_price,
                    "exit_price": exit_price,
                    "quantity": quantity,
                    "gross_pnl": gross_pnl,
                    "commission": commission,
                    "timeframe": "M5",
                    "entry_at": entry_time,
                    "exit_at": exit_time
                })
                
            except (ValueError, KeyError, TypeError) as e:
                logger.warning(f"Failed to parse Bybit trade row: {str(e)}")
                continue
        
        if not trades:
            logger.error("No valid trades found in Bybit CSV")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No valid trades found in CSV file"
            )
        
        logger.info(f"Successfully parsed {len(trades)} trades from Bybit CSV")
        return trades