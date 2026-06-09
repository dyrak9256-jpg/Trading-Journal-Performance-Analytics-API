# app/schemas/strategy.py
from pydantic import BaseModel, Field
from datetime import datetime


class StrategyBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    description: str | None = None


class StrategyCreate(StrategyBase):
    pass


class StrategyUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=150)
    description: str | None = None


class StrategyResponse(StrategyBase):
    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True