# app/routers/trades.py
import logging
from fastapi import APIRouter, Depends, status, UploadFile, File, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.trade import (
    TradeCreate,
    TradeUpdate,
    TradeResponse,
    TradeFilter,
    TradeListResponse
)
from app.services.trade_service import (
    create_trade,
    get_trades,
    get_trade_by_id,
    update_trade,
    delete_trade,
    bulk_create_trades
)
from app.services.parsers import ParserFactory
from app.dependencies.database import get_db
from app.dependencies.auth import get_current_active_user
from app.models.user import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/trades", tags=["Trades"])


@router.post("/", response_model=TradeResponse, status_code=status.HTTP_201_CREATED)
async def create_new_trade(
    trade_data: TradeCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    return await create_trade(db, trade_data, current_user)


@router.get("/", response_model=TradeListResponse)
async def list_trades(
    account_id: int = Query(...),
    ticker: str | None = None,
    timeframe: str | None = None,
    sort_by: str = "entry_at",
    order: str = "desc",
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    filters = TradeFilter(
        account_id=account_id,
        ticker=ticker,
        timeframe=timeframe,
        sort_by=sort_by,
        order=order,
        limit=limit,
        offset=offset
    )
    return await get_trades(db, filters, current_user)


@router.get("/{trade_id}", response_model=TradeResponse)
async def get_trade(
    trade_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    return await get_trade_by_id(db, trade_id, current_user)


@router.put("/{trade_id}", response_model=TradeResponse)
async def update_existing_trade(
    trade_id: int,
    trade_data: TradeUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    return await update_trade(db, trade_id, trade_data, current_user)


@router.delete("/{trade_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_existing_trade(
    trade_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    await delete_trade(db, trade_id, current_user)


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_trades_csv(
    account_id: int = Query(...),
    broker: str = Query(...),
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    logger.info(f"CSV upload request: account_id={account_id}, broker={broker}, filename={file.filename}")
    
    file_bytes = await file.read()
    trades_data = await ParserFactory.parse(file_bytes, broker)
    count = await bulk_create_trades(db, trades_data, account_id, current_user)
    
    return {"message": f"Successfully imported {count} trades", "imported_count": count}