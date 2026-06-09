# app/routers/accounts.py
import logging
from fastapi import APIRouter, Depends, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.account import AccountCreate, AccountUpdate, AccountResponse
from app.services.account_service import (
    create_account,
    get_user_accounts,
    get_account_by_id,
    update_account,
    delete_account
)
from app.dependencies.database import get_db
from app.dependencies.auth import get_current_active_user
from app.models.user import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/accounts", tags=["Accounts"])


@router.post("/", response_model=AccountResponse, status_code=status.HTTP_201_CREATED)
async def create_new_account(
    account_data: AccountCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    return await create_account(db, account_data, current_user)


@router.get("/", response_model=list[AccountResponse])
async def list_accounts(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    return await get_user_accounts(db, current_user, skip, limit)


@router.get("/{account_id}", response_model=AccountResponse)
async def get_account(
    account_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    return await get_account_by_id(db, account_id, current_user)


@router.put("/{account_id}", response_model=AccountResponse)
async def update_existing_account(
    account_id: int,
    account_data: AccountUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    return await update_account(db, account_id, account_data, current_user)


@router.delete("/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_existing_account(
    account_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    await delete_account(db, account_id, current_user)