# app/routers/strategies.py
import logging
from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.strategy import StrategyCreate, StrategyUpdate, StrategyResponse
from app.services.strategy_service import (
    create_strategy,
    get_user_strategies,
    get_strategy_by_id,
    update_strategy,
    delete_strategy
)
from app.dependencies.database import get_db
from app.dependencies.auth import get_current_active_user
from app.models.user import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/strategies", tags=["Strategies"])


@router.post("/", response_model=StrategyResponse, status_code=status.HTTP_201_CREATED)
async def create_new_strategy(
    strategy_data: StrategyCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    return await create_strategy(db, strategy_data, current_user)


@router.get("/", response_model=list[StrategyResponse])
async def list_strategies(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    return await get_user_strategies(db, current_user, skip, limit)


@router.get("/{strategy_id}", response_model=StrategyResponse)
async def get_strategy(
    strategy_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    return await get_strategy_by_id(db, strategy_id, current_user)


@router.put("/{strategy_id}", response_model=StrategyResponse)
async def update_existing_strategy(
    strategy_id: int,
    strategy_data: StrategyUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    return await update_strategy(db, strategy_id, strategy_data, current_user)


@router.delete("/{strategy_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_existing_strategy(
    strategy_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    await delete_strategy(db, strategy_id, current_user)