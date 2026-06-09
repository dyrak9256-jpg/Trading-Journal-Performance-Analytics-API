# app/routers/analytics.py
import logging
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.analytics import AnalyticsSummary
from app.services.analytics_engine import calculate_analytics
from app.dependencies.database import get_db
from app.dependencies.auth import get_current_active_user
from app.models.user import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/analytics", tags=["Analytics"])


@router.get("/dashboard", response_model=AnalyticsSummary)
async def get_analytics_dashboard(
    account_id: int = Query(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    logger.info(f"Analytics dashboard requested for account {account_id}, user {current_user.id}")
    return await calculate_analytics(db, account_id, current_user)