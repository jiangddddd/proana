from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import BigInteger, Date, DateTime, Float, Integer, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, utcnow

BIGINT_PK = BigInteger().with_variant(Integer, "sqlite")


class BenchmarkInfo(Base):
    __tablename__ = "benchmark_info"

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), index=True)
    symbol: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    market: Mapped[str] = mapped_column(String(20), index=True)
    yahoo_symbol: Mapped[str | None] = mapped_column(String(30), nullable=True)
    tushare_symbol: Mapped[str | None] = mapped_column(String(30), nullable=True)
    akshare_symbol: Mapped[str | None] = mapped_column(String(30), nullable=True)
    category: Mapped[str | None] = mapped_column(String(30), nullable=True)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class BenchmarkQuote(Base):
    __tablename__ = "benchmark_quotes"
    __table_args__ = (UniqueConstraint("benchmark_id", "trade_date", name="uniq_benchmark_date"),)

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    benchmark_id: Mapped[int] = mapped_column(BIGINT_PK, nullable=False, index=True)
    trade_date: Mapped[date] = mapped_column(Date, index=True)
    open_price: Mapped[float | None] = mapped_column(Numeric(18, 4), nullable=True)
    high_price: Mapped[float | None] = mapped_column(Numeric(18, 4), nullable=True)
    low_price: Mapped[float | None] = mapped_column(Numeric(18, 4), nullable=True)
    close_price: Mapped[float | None] = mapped_column(Numeric(18, 4), nullable=True)
    pre_close_price: Mapped[float | None] = mapped_column(Numeric(18, 4), nullable=True)
    change_amount: Mapped[float | None] = mapped_column(Numeric(18, 4), nullable=True)
    pct_chg: Mapped[float | None] = mapped_column(Numeric(10, 4), nullable=True)
    volume: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    amount: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)
    source: Mapped[str] = mapped_column(String(30), default="yfinance")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)
