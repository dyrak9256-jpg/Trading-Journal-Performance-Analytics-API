from pydantic import BaseModel, Field
from datetime import datetime


class StrategyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    description: str | None = None


class StrategyUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=150)
    description: str | None = None


class StrategyResponse(BaseModel):
    id: int
    user_id: int
    name: str
    description: str | None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True