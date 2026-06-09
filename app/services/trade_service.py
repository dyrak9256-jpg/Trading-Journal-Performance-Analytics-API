# app/services/trade_service.py
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from sqlalchemy.orm import selectinload
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from fastapi import HTTPException, status

from app.models.trade import Trade
from app.models.account import Account
from app.models.user import User
from app.schemas.trade import TradeCreate, TradeUpdate, TradeFilter
from app.utils.validators import calculate_net_pnl

logger = logging.getLogger(__name__)


async def _verify_account_ownership(db: AsyncSession, account_id: int, user_id: int) -> Account:
    result = await db.execute(
        select(Account).where(Account.id == account_id)
    )
    account = result.scalar_one_or_none()
    
    if not account:
        logger.warning(f"Account {account_id} not found")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found"
        )
    
    if account.user_id != user_id:
        logger.warning(f"Access denied: User {user_id} attempted to access account {account_id}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this account"
        )
    
    return account


async def create_trade(db: AsyncSession, trade_data: TradeCreate, user: User) -> Trade:
    logger.info(f"Creating trade for account {trade_data.account_id}, user {user.id}")
    
    await _verify_account_ownership(db, trade_data.account_id, user.id)
    
    net_pnl = calculate_net_pnl(trade_data.gross_pnl, trade_data.commission)
    
    new_trade = Trade(
        account_id=trade_data.account_id,
        strategy_id=trade_data.strategy_id,
        ticker=trade_data.ticker,
        timeframe=trade_data.timeframe,
        direction=trade_data.direction,
        entry_price=trade_data.entry_price,
        exit_price=trade_data.exit_price,
        quantity=trade_data.quantity,
        stop_loss=trade_data.stop_loss,
        take_profit=trade_data.take_profit,
        gross_pnl=trade_data.gross_pnl,
        commission=trade_data.commission,
        net_pnl=net_pnl,
        entry_at=trade_data.entry_at,
        exit_at=trade_data.exit_at
    )
    
    db.add(new_trade)
    
    try:
        await db.commit()
        await db.refresh(new_trade)
    except IntegrityError as e:
        await db.rollback()
        logger.error(f"Integrity error creating trade: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Trade with this data already exists or invalid data"
        )
    except SQLAlchemyError as e:
        await db.rollback()
        logger.error(f"Database error creating trade: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred"
        )
    
    logger.info(f"Trade created: ID {new_trade.id}, Ticker {new_trade.ticker}, Net PnL {new_trade.net_pnl}")
    return new_trade


async def get_trades(db: AsyncSession, filters: TradeFilter, user: User) -> dict:
    logger.debug(f"Fetching trades for account {filters.account_id}, user {user.id}")
    
    await _verify_account_ownership(db, filters.account_id, user.id)
    
    try:
        query = select(Trade).where(
            and_(
                Trade.account_id == filters.account_id,
                Trade.is_deleted == False
            )
        ).options(
            selectinload(Trade.strategy),
            selectinload(Trade.tags)
        )
        
        if filters.ticker:
            query = query.where(Trade.ticker == filters.ticker.upper())
        
        if filters.timeframe:
            query = query.where(Trade.timeframe == filters.timeframe.upper())
        
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await db.execute(count_query)
        total = total_result.scalar()
        
        order_column = Trade.entry_at if filters.sort_by == "entry_at" else Trade.net_pnl
        
        if filters.order == "asc":
            query = query.order_by(order_column.asc())
        else:
            query = query.order_by(order_column.desc())
        
        query = query.offset(filters.offset).limit(filters.limit)
        
        result = await db.execute(query)
        trades = list(result.scalars().all())
        
        logger.debug(f"Found {len(trades)} trades (total: {total})")
        return {"total": total, "items": trades}
        
    except SQLAlchemyError as e:
        logger.error(f"Database error fetching trades: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred"
        )


async def get_trade_by_id(db: AsyncSession, trade_id: int, user: User) -> Trade:
    logger.debug(f"Fetching trade {trade_id} for user {user.id}")
    
    try:
        result = await db.execute(
            select(Trade)
            .where(
                and_(
                    Trade.id == trade_id,
                    Trade.is_deleted == False
                )
            )
            .options(
                selectinload(Trade.account),
                selectinload(Trade.strategy),
                selectinload(Trade.tags)
            )
        )
        trade = result.scalar_one_or_none()
    except SQLAlchemyError as e:
        logger.error(f"Database error fetching trade {trade_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred"
        )
    
    if not trade:
        logger.warning(f"Trade {trade_id} not found")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trade not found"
        )
    
    if trade.account.user_id != user.id:
        logger.warning(f"Access denied: User {user.id} attempted to access trade {trade_id}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this trade"
        )
    
    return trade


async def update_trade(
    db: AsyncSession, 
    trade_id: int, 
    trade_data: TradeUpdate, 
    user: User
) -> Trade:
    logger.info(f"Updating trade {trade_id} for user {user.id}")
    
    trade = await get_trade_by_id(db, trade_id, user)
    
    update_fields = trade_data.model_dump(exclude_unset=True)
    
    for field, value in update_fields.items():
        setattr(trade, field, value)
    
    if trade_data.gross_pnl is not None or trade_data.commission is not None:
        trade.net_pnl = calculate_net_pnl(trade.gross_pnl, trade.commission)
    
    try:
        await db.commit()
        await db.refresh(trade)
    except IntegrityError as e:
        await db.rollback()
        logger.error(f"Integrity error updating trade {trade_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid trade data"
        )
    except SQLAlchemyError as e:
        await db.rollback()
        logger.error(f"Database error updating trade {trade_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred"
        )
    
    logger.info(f"Trade {trade_id} updated successfully")
    return trade


async def delete_trade(db: AsyncSession, trade_id: int, user: User) -> None:
    logger.info(f"Soft deleting trade {trade_id} for user {user.id}")
    
    trade = await get_trade_by_id(db, trade_id, user)
    trade.is_deleted = True
    
    try:
        await db.commit()
    except SQLAlchemyError as e:
        await db.rollback()
        logger.error(f"Failed to delete trade {trade_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete trade"
        )
    
    logger.info(f"Trade {trade_id} soft deleted successfully")


async def bulk_create_trades(db: AsyncSession, trades_data: list[dict], account_id: int, user: User) -> int:
    logger.info(f"Bulk creating {len(trades_data)} trades for account {account_id}, user {user.id}")
    
    await _verify_account_ownership(db, account_id, user.id)
    
    trades = []
    failed_count = 0
    
    for trade_dict in trades_data:
        try:
            net_pnl = calculate_net_pnl(trade_dict["gross_pnl"], trade_dict.get("commission", 0))
            trade_dict["net_pnl"] = net_pnl
            trade_dict["account_id"] = account_id
            trades.append(Trade(**trade_dict))
        except Exception as e:
            failed_count += 1
            logger.error(f"Failed to create trade from data {trade_dict}: {str(e)}")
            continue
    
    if not trades:
        logger.warning("No valid trades to insert after processing")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No valid trades to import"
        )
    
    try:
        db.add_all(trades)
        await db.commit()
    except IntegrityError as e:
        await db.rollback()
        logger.error(f"Integrity error during bulk insert: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Some trades already exist or contain invalid data"
        )
    except SQLAlchemyError as e:
        await db.rollback()
        logger.error(f"Failed to bulk insert trades: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to import trades"
        )
    
    logger.info(f"Successfully imported {len(trades)} trades for account {account_id} (failed: {failed_count})")
    return len(trades)