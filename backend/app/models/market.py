from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import BigInteger, Date, DateTime, Integer, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, new_id, utcnow

BIGINT_PK = BigInteger().with_variant(Integer, "sqlite")


class Security(Base):
    __tablename__ = "securities"

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    ts_code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    symbol: Mapped[str] = mapped_column(String(20), index=True)
    sec_name: Mapped[str] = mapped_column(String(100))
    fullname: Mapped[str | None] = mapped_column(String(255), nullable=True)
    enname: Mapped[str | None] = mapped_column(String(255), nullable=True)
    cnspell: Mapped[str | None] = mapped_column(String(100), nullable=True)
    market: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    exchange: Mapped[str | None] = mapped_column(String(20), nullable=True)
    area: Mapped[str | None] = mapped_column(String(100), nullable=True)
    industry: Mapped[str | None] = mapped_column(String(100), nullable=True)
    curr_type: Mapped[str | None] = mapped_column(String(20), nullable=True)
    list_status: Mapped[str] = mapped_column(String(1), default="L", index=True)
    list_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    delist_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_hs: Mapped[str | None] = mapped_column(String(1), nullable=True)
    act_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    act_ent_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    asset_type: Mapped[str] = mapped_column(String(20), default="stock")
    is_active: Mapped[bool] = mapped_column(Integer, default=1)
    source: Mapped[str] = mapped_column(String(30), default="tushare")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class AShareSecurity(Base):
    __tablename__ = "security_master_a_share"

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    ts_code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    symbol: Mapped[str] = mapped_column(String(20), index=True)
    sec_name: Mapped[str] = mapped_column(String(100))
    fullname: Mapped[str | None] = mapped_column(String(255), nullable=True)
    enname: Mapped[str | None] = mapped_column(String(255), nullable=True)
    cnspell: Mapped[str | None] = mapped_column(String(100), nullable=True)
    market: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    exchange: Mapped[str | None] = mapped_column(String(20), nullable=True, index=True)
    area: Mapped[str | None] = mapped_column(String(100), nullable=True)
    industry: Mapped[str | None] = mapped_column(String(100), nullable=True)
    curr_type: Mapped[str | None] = mapped_column(String(20), nullable=True)
    list_status: Mapped[str] = mapped_column(String(1), default="L", index=True)
    list_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    delist_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_hs: Mapped[str | None] = mapped_column(String(1), nullable=True)
    act_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    act_ent_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    source: Mapped[str] = mapped_column(String(30), default="tushare")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class HKStockSecurity(Base):
    __tablename__ = "security_master_hk_stock"

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    ts_code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    symbol: Mapped[str] = mapped_column(String(20), index=True)
    sec_name: Mapped[str] = mapped_column(String(100))
    fullname: Mapped[str | None] = mapped_column(String(255), nullable=True)
    enname: Mapped[str | None] = mapped_column(String(255), nullable=True)
    cnspell: Mapped[str | None] = mapped_column(String(100), nullable=True)
    market: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    exchange: Mapped[str | None] = mapped_column(String(20), nullable=True, index=True)
    area: Mapped[str | None] = mapped_column(String(100), nullable=True)
    industry: Mapped[str | None] = mapped_column(String(100), nullable=True)
    curr_type: Mapped[str | None] = mapped_column(String(20), nullable=True)
    list_status: Mapped[str] = mapped_column(String(1), default="L", index=True)
    list_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    delist_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    source: Mapped[str] = mapped_column(String(30), default="tushare")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class USStockSecurity(Base):
    __tablename__ = "security_master_us_stock"

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    ts_code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    symbol: Mapped[str] = mapped_column(String(20), index=True)
    sec_name: Mapped[str] = mapped_column(String(100))
    fullname: Mapped[str | None] = mapped_column(String(255), nullable=True)
    enname: Mapped[str | None] = mapped_column(String(255), nullable=True)
    cnspell: Mapped[str | None] = mapped_column(String(100), nullable=True)
    market: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    exchange: Mapped[str | None] = mapped_column(String(20), nullable=True, index=True)
    area: Mapped[str | None] = mapped_column(String(100), nullable=True)
    industry: Mapped[str | None] = mapped_column(String(100), nullable=True)
    curr_type: Mapped[str | None] = mapped_column(String(20), nullable=True)
    list_status: Mapped[str] = mapped_column(String(1), default="L", index=True)
    list_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    delist_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    source: Mapped[str] = mapped_column(String(30), default="tushare")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class ASharePublicFund(Base):
    __tablename__ = "security_master_cn_public_fund"

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    ts_code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    symbol: Mapped[str] = mapped_column(String(20), index=True)
    fund_name: Mapped[str] = mapped_column(String(120))
    management: Mapped[str | None] = mapped_column(String(120), nullable=True)
    custodian: Mapped[str | None] = mapped_column(String(120), nullable=True)
    fund_type: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    invest_type: Mapped[str | None] = mapped_column(String(80), nullable=True)
    benchmark: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str | None] = mapped_column(String(30), nullable=True, index=True)
    market: Mapped[str | None] = mapped_column(String(50), nullable=True)
    exchange: Mapped[str | None] = mapped_column(String(20), nullable=True, index=True)
    list_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    issue_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    delist_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    source: Mapped[str] = mapped_column(String(30), default="tushare")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class SecurityIndustryMap(Base):
    __tablename__ = "security_industry_map"
    __table_args__ = (
        UniqueConstraint("market", "code", "industry_source", "industry_code", name="uniq_security_industry_map"),
    )

    market: Mapped[str] = mapped_column(String(20), primary_key=True)
    code: Mapped[str] = mapped_column(String(30), primary_key=True)
    industry_source: Mapped[str] = mapped_column(String(30), primary_key=True)
    industry_code: Mapped[str] = mapped_column(String(30), primary_key=True)
    industry_name: Mapped[str] = mapped_column(String(120), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class TradeCalendar(Base):
    __tablename__ = "trade_calendar"
    __table_args__ = (UniqueConstraint("exchange", "cal_date", name="uniq_exchange_date"),)

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    market: Mapped[str] = mapped_column(String(16), index=True, default="")
    exchange: Mapped[str] = mapped_column(String(20), index=True)
    cal_date: Mapped[date] = mapped_column(Date, index=True)
    is_open: Mapped[bool] = mapped_column(Integer)
    pretrade_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    nexttrade_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    source: Mapped[str] = mapped_column(String(32), default="tushare")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class SecurityPriceDaily(Base):
    __tablename__ = "security_price_daily"
    __table_args__ = (UniqueConstraint("ts_code", "trade_date", name="uniq_ts_trade_date"),)

    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    security_id: Mapped[int | None] = mapped_column(BIGINT_PK, nullable=True, index=True)
    ts_code: Mapped[str] = mapped_column(String(20), index=True)
    trade_date: Mapped[date] = mapped_column(Date, index=True)
    open_price: Mapped[float | None] = mapped_column(Numeric(18, 4), nullable=True)
    high_price: Mapped[float | None] = mapped_column(Numeric(18, 4), nullable=True)
    low_price: Mapped[float | None] = mapped_column(Numeric(18, 4), nullable=True)
    close_price: Mapped[float | None] = mapped_column(Numeric(18, 4), nullable=True)
    pre_close_price: Mapped[float | None] = mapped_column(Numeric(18, 4), nullable=True)
    change_amount: Mapped[float | None] = mapped_column(Numeric(18, 4), nullable=True)
    pct_chg: Mapped[float | None] = mapped_column(Numeric(10, 4), nullable=True)
    vol: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    amount: Mapped[float | None] = mapped_column(Numeric(20, 4), nullable=True)
    adj_factor: Mapped[float | None] = mapped_column(Numeric(20, 8), nullable=True)
    source: Mapped[str] = mapped_column(String(30), default="tushare")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class CryptoAsset(Base):
    __tablename__ = "crypto_assets"
    __table_args__ = (
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    coingecko_id: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    symbol: Mapped[str] = mapped_column(String(50), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    image_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    market_cap_rank: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    platforms_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Integer, default=1)
    source: Mapped[str] = mapped_column(String(30), default="coingecko")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)


class CryptoLatestQuote(Base):
    __tablename__ = "crypto_latest_quotes"
    __table_args__ = (
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    coingecko_id: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    price_usd: Mapped[float | None] = mapped_column(Numeric(24, 8), nullable=True)
    market_cap_usd: Mapped[float | None] = mapped_column(Numeric(24, 2), nullable=True)
    volume_24h_usd: Mapped[float | None] = mapped_column(Numeric(24, 2), nullable=True)
    change_24h_pct: Mapped[float | None] = mapped_column(Numeric(10, 4), nullable=True)
    last_updated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    source: Mapped[str] = mapped_column(String(30), default="coingecko")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

