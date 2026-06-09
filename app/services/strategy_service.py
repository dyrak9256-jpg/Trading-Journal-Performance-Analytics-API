import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from fastapi import HTTPException, status
from app.models.strategy import Strategy
from app.models.user import User
from app.schemas.strategy import StrategyCreate, StrategyUpdate

logger = logging.getLogger(__name__)


async def create_strategy(db: AsyncSession, strategy_data: StrategyCreate, user: User) -> Strategy:
    logger.info(f"Creating strategy for user {user.id}: {strategy_data.name}")
    
    new_strategy = Strategy(
        user_id=user.id,
        name=strategy_data.name,
        description=strategy_data.description
    )
    
    db.add(new_strategy)
    
    try:
        await db.commit()
        await db.refresh(new_strategy)
    except IntegrityError as e:
        await db.rollback()
        logger.error(f"Integrity error creating strategy: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Strategy with this name already exists or invalid data"
        )
    except SQLAlchemyError as e:
        await db.rollback()
        logger.error(f"Database error creating strategy: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred"
        )
    
    logger.info(f"Strategy created: ID {new_strategy.id}, User {user.id}")
    return new_strategy


async def get_user_strategies(db: AsyncSession, user: User, skip: int = 0, limit: int = 100) -> list[Strategy]:
    logger.debug(f"Fetching strategies for user {user.id} (skip={skip}, limit={limit})")
    
    try:
        result = await db.execute(
            select(Strategy)
            .where(Strategy.user_id == user.id)
            .order_by(Strategy.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        strategies = list(result.scalars().all())
        logger.debug(f"Found {len(strategies)} strategies for user {user.id}")
        return strategies
    except SQLAlchemyError as e:
        logger.error(f"Database error fetching strategies: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred"
        )


async def get_strategy_by_id(db: AsyncSession, strategy_id: int, user: User) -> Strategy:
    logger.debug(f"Fetching strategy {strategy_id} for user {user.id}")
    
    try:
        result = await db.execute(select(Strategy).where(Strategy.id == strategy_id))
        strategy = result.scalar_one_or_none()
    except SQLAlchemyError as e:
        logger.error(f"Database error fetching strategy {strategy_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred"
        )
    
    if not strategy:
        logger.warning(f"Strategy {strategy_id} not found")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Strategy not found"
        )
    
    if strategy.user_id != user.id:
        logger.warning(f"Access denied: User {user.id} attempted to access strategy {strategy_id} owned by user {strategy.user_id}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this strategy"
        )
    
    return strategy


async def update_strategy(
    db: AsyncSession, 
    strategy_id: int, 
    strategy_data: StrategyUpdate, 
    user: User
) -> Strategy:
    logger.info(f"Updating strategy {strategy_id} for user {user.id}")
    
    strategy = await get_strategy_by_id(db, strategy_id, user)
    
    if strategy_data.name is not None:
        strategy.name = strategy_data.name
    if strategy_data.description is not None:
        strategy.description = strategy_data.description
    
    try:
        await db.commit()
        await db.refresh(strategy)
    except IntegrityError as e:
        await db.rollback()
        logger.error(f"Integrity error updating strategy {strategy_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid strategy data"
        )
    except SQLAlchemyError as e:
        await db.rollback()
        logger.error(f"Database error updating strategy {strategy_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred"
        )
    
    logger.info(f"Strategy {strategy_id} updated successfully")
    return strategy


async def delete_strategy(db: AsyncSession, strategy_id: int, user: User) -> None:
    logger.info(f"Deleting strategy {strategy_id} for user {user.id}")
    
    strategy = await get_strategy_by_id(db, strategy_id, user)
    
    try:
        await db.delete(strategy)
        await db.commit()
    except SQLAlchemyError as e:
        await db.rollback()
        logger.error(f"Database error deleting strategy {strategy_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred"
        )
    
    logger.info(f"Strategy {strategy_id} deleted successfully")