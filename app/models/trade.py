# app/models/trade.py
from sqlalchemy import (
    Column,
    Integer,
    String,
    ForeignKey,
    Numeric,
    DateTime,
    Index,
    UniqueConstraint,
    CheckConstraint
)
from sqlalchemy.orm import relationship

from app.database import Base
from app.models.base import TimestampMixin, SoftDeleteMixin
from app.models.tag import trade_tags


class Trade(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "trades"
    __table_args__ = (
        UniqueConstraint(
            'account_id',
            'ticker',
            'entry_at',
            'exit_at',
            name='uix_trade_unique'
        ),
        Index('ix_trades_account_ticker', 'account_id', 'ticker'),
        Index('ix_trades_account_timeframe', 'account_id', 'timeframe'),
        Index('ix_trades_entry_at_desc', 'entry_at', postgresql_using='btree'),
        Index('ix_trades_net_pnl', 'net_pnl'),
        CheckConstraint('entry_price > 0', name='check_positive_entry_price'),
        CheckConstraint('exit_price > 0', name='check_positive_exit_price'),
        CheckConstraint('quantity > 0', name='check_positive_quantity'),
        CheckConstraint('commission >= 0', name='check_non_negative_commission'),
        CheckConstraint(
            "direction IN ('LONG', 'SHORT')",
            name='check_valid_direction'
        ),
        CheckConstraint(
            "timeframe IN ('M1', 'M5', 'M15', 'H1', 'H4', 'D1')",
            name='check_valid_timeframe'
        ),
        CheckConstraint('exit_at > entry_at', name='check_exit_after_entry'),
    )

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    account_id = Column(
        Integer,
        ForeignKey("accounts.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    strategy_id = Column(
        Integer,
        ForeignKey("strategies.id", ondelete="SET NULL"),
        nullable=True
    )
    ticker = Column(String(20), nullable=False, index=True)
    timeframe = Column(String(10), nullable=False, index=True)
    direction = Column(String(10), nullable=False)
    entry_price = Column(Numeric(18, 8), nullable=False)
    exit_price = Column(Numeric(18, 8), nullable=False)
    quantity = Column(Numeric(18, 8), nullable=False)
    stop_loss = Column(Numeric(18, 8), nullable=True)
    take_profit = Column(Numeric(18, 8), nullable=True)
    gross_pnl = Column(Numeric(16, 4), nullable=False)
    commission = Column(Numeric(12, 4), default=0.0000, nullable=False)
    net_pnl = Column(Numeric(16, 4), nullable=False, index=True)
    entry_at = Column(DateTime(timezone=True), nullable=False, index=True)
    exit_at = Column(DateTime(timezone=True), nullable=False)

    account = relationship("Account", back_populates="trades")
    strategy = relationship("Strategy", back_populates="trades")
    tags = relationship(
        "Tag",
        secondary=trade_tags,
        lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<Trade(id={self.id}, ticker={self.ticker}, net_pnl={self.net_pnl})>"