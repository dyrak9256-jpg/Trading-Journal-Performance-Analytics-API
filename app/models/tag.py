# app/models/tag.py
from sqlalchemy import Column, Integer, String, Table, ForeignKey, CheckConstraint

from app.database import Base


trade_tags = Table(
    "trade_tags",
    Base.metadata,
    Column(
        "trade_id",
        Integer,
        ForeignKey("trades.id", ondelete="CASCADE"),
        primary_key=True
    ),
    Column(
        "tag_id",
        Integer,
        ForeignKey("tags.id", ondelete="CASCADE"),
        primary_key=True
    )
)


class Tag(Base):
    __tablename__ = "tags"
    __table_args__ = (
        CheckConstraint(
            "category IN ('PSYCHOLOGY', 'ERROR', 'CONTEXT')",
            name='check_valid_category'
        ),
    )

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(50), unique=True, nullable=False, index=True)
    category = Column(String(30), nullable=False, index=True)

    def __repr__(self) -> str:
        return f"<Tag(id={self.id}, name={self.name}, category={self.category})>"