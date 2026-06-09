import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from fastapi import HTTPException, status
from app.models.account import Account
from app.models.user import User
from app.schemas.account import AccountCreate, AccountUpdate

logger = logging.getLogger(__name__)


async def create_account(db: AsyncSession, account_data: AccountCreate, user: User) -> Account:
    logger.info(f"Creating account for user {user.id}: {account_data.name}")
    
    new_account = Account(
        user_id=user.id,
        name=account_data.name,
        broker=account_data.broker.upper(),
        initial_balance=account_data.initial_balance,
        currency=account_data.currency.upper()
    )
    
    db.add(new_account)
    
    try:
        await db.commit()
        await db.refresh(new_account)
    except IntegrityError as e:
        await db.rollback()
        logger.error(f"Integrity error creating account: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Account with this name already exists or invalid data"
        )
    except SQLAlchemyError as e:
        await db.rollback()
        logger.error(f"Database error creating account: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred"
        )
    
    logger.info(f"Account created: ID {new_account.id}, User {user.id}")
    return new_account


async def get_user_accounts(db: AsyncSession, user: User, skip: int = 0, limit: int = 100) -> list[Account]:
    logger.debug(f"Fetching accounts for user {user.id} (skip={skip}, limit={limit})")
    
    try:
        result = await db.execute(
            select(Account)
            .where(Account.user_id == user.id)
            .order_by(Account.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        accounts = list(result.scalars().all())
        logger.debug(f"Found {len(accounts)} accounts for user {user.id}")
        return accounts
    except SQLAlchemyError as e:
        logger.error(f"Database error fetching accounts: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred"
        )


async def get_account_by_id(db: AsyncSession, account_id: int, user: User) -> Account:
    logger.debug(f"Fetching account {account_id} for user {user.id}")
    
    try:
        result = await db.execute(select(Account).where(Account.id == account_id))
        account = result.scalar_one_or_none()
    except SQLAlchemyError as e:
        logger.error(f"Database error fetching account {account_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred"
        )
    
    if not account:
        logger.warning(f"Account {account_id} not found")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found"
        )
    
    if account.user_id != user.id:
        logger.warning(f"Access denied: User {user.id} attempted to access account {account_id} owned by user {account.user_id}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this account"
        )
    
    return account


async def update_account(
    db: AsyncSession, 
    account_id: int, 
    account_data: AccountUpdate, 
    user: User
) -> Account:
    logger.info(f"Updating account {account_id} for user {user.id}")
    
    account = await get_account_by_id(db, account_id, user)
    
    if account_data.name is not None:
        account.name = account_data.name
    if account_data.initial_balance is not None:
        account.initial_balance = account_data.initial_balance
    if account_data.currency is not None:
        account.currency = account_data.currency.upper()
    
    try:
        await db.commit()
        await db.refresh(account)
    except IntegrityError as e:
        await db.rollback()
        logger.error(f"Integrity error updating account {account_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid account data"
        )
    except SQLAlchemyError as e:
        await db.rollback()
        logger.error(f"Database error updating account {account_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred"
        )
    
    logger.info(f"Account {account_id} updated successfully")
    return account


async def delete_account(db: AsyncSession, account_id: int, user: User) -> None:
    logger.info(f"Deleting account {account_id} for user {user.id}")
    
    account = await get_account_by_id(db, account_id, user)
    
    try:
        await db.delete(account)
        await db.commit()
    except SQLAlchemyError as e:
        await db.rollback()
        logger.error(f"Database error deleting account {account_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred"
        )
    
    logger.info(f"Account {account_id} deleted successfully")