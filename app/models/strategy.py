# app/models/strategy.py
from sqlalchemy import Column, Integer, String, Text, ForeignKey
from sqlalchemy.orm import relationship

from app.database import Base
from app.models.base import TimestampMixin


class Strategy(Base, TimestampMixin):
    __tablename__ = "strategies"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    name = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)

    creator = relationship("User", back_populates="strategies")
    trades = relationship(
        "Trade",
        back_populates="strategy",
        lazy="noload"
    )

    def __repr__(self) -> str:
        return f"<Strategy(id={self.id}, name={self.name})>"