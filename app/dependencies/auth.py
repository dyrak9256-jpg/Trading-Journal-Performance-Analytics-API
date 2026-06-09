# app/dependencies/auth.py
import logging
from datetime import datetime
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.user import User
from app.utils.security import decode_access_token
from app.dependencies.database import get_db

logger = logging.getLogger(__name__)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db)
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        payload = decode_access_token(token)
        if payload is None:
            logger.warning("Invalid token: decoding failed")
            raise credentials_exception
        
        email: str = payload.get("sub")
        if email is None:
            logger.warning("Invalid token: missing 'sub' claim")
            raise credentials_exception
        
        exp = payload.get("exp")
        if exp is None:
            logger.warning("Invalid token: missing 'exp' claim")
            raise credentials_exception
        
        if datetime.utcnow().timestamp() > exp:
            logger.warning(f"Token expired for user: {email}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has expired",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Token validation error: {str(e)}")
        raise credentials_exception
    
    try:
        result = await db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
    except Exception as e:
        logger.error(f"Database error while fetching user {email}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error"
        )
    
    if user is None:
        logger.warning(f"User not found: {email}")
        raise credentials_exception
    
    logger.debug(f"User authenticated: {user.email}")
    return user


async def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    return current_user