from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import relationship
from app.models.base import TimestampMixin
from app.database import Base


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)

    accounts = relationship("Account", back_populates="owner", cascade="all, delete-orphan")
    strategies = relationship("Strategy", back_populates="creator", cascade="all, delete-orphan")