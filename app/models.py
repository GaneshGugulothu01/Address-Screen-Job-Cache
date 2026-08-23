from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, Numeric, Text, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Wallet(Base):
    __tablename__ = "wallets"

    address: Mapped[str] = mapped_column(Text, primary_key=True)
    first_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)


class Label(Base):
    __tablename__ = "labels"
    __table_args__ = (UniqueConstraint("address", "tag"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    address: Mapped[str] = mapped_column(Text, ForeignKey("wallets.address"), nullable=False)
    tag: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(Text, nullable=False)


class Transfer(Base):
    __tablename__ = "transfers"
    __table_args__ = (
        Index("idx_transfers_from", "from_address"),
        Index("idx_transfers_to", "to_address"),
        Index("idx_transfers_from_time", "from_address", "occurred_at"),
        Index("idx_transfers_to_time", "to_address", "occurred_at"),
    )

    tx_hash: Mapped[str] = mapped_column(Text, primary_key=True)
    from_address: Mapped[str] = mapped_column(Text, ForeignKey("wallets.address"), nullable=False)
    to_address: Mapped[str] = mapped_column(Text, ForeignKey("wallets.address"), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(24, 8), nullable=False)
    asset: Mapped[str] = mapped_column(Text, nullable=False, default="ETH")
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ScreenJob(Base):
    __tablename__ = "screen_jobs"
    __table_args__ = (Index("idx_jobs_status", "status"),)

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    address: Mapped[str] = mapped_column(Text, ForeignKey("wallets.address"), nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="queued")
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    result: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    error: Mapped[str | None] = mapped_column(Text)
    cache_hit: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=text("now()")
    )
