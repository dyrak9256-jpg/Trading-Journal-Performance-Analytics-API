# app/models/account.py
from sqlalchemy import Column, Integer, String, ForeignKey, Numeric, Index, CheckConstraint
from sqlalchemy.orm import relationship

from app.database import Base
from app.models.base import TimestampMixin


class Account(Base, TimestampMixin):
    __tablename__ = "accounts"
    __table_args__ = (
        Index('ix_accounts_user_id', 'user_id'),
        CheckConstraint('initial_balance >= 0', name='check_positive_balance'),
        CheckConstraint(
            "broker IN ('BINANCE', 'BYBIT', 'MT4', 'MT5')",
            name='check_valid_broker'
        ),
    )

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    name = Column(String(100), nullable=False)
    broker = Column(String(50), nullable=False)
    initial_balance = Column(Numeric(16, 4), nullable=False)
    currency = Column(String(10), default="USD", nullable=False)

    owner = relationship("User", back_populates="accounts")
    trades = relationship(
        "Trade",
        back_populates="account",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="noload"
    )

    def __repr__(self) -> str:
        return f"<Account(id={self.id}, name={self.name}, broker={self.broker})>"