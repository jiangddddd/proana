from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, JSON, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, new_id, utcnow


class Portfolio(Base):
    __tablename__ = "portfolios"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String(100))
    tag: Mapped[str | None] = mapped_column(String(100), nullable=True)
    benchmark: Mapped[str | None] = mapped_column(String(50), nullable=True)
    risk_preference: Mapped[str | None] = mapped_column(String(30), nullable=True)
    financing_liability: Mapped[float] = mapped_column(Float, default=0)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    user: Mapped["User"] = relationship(back_populates="portfolios")
    holdings: Mapped[list["Holding"]] = relationship(back_populates="portfolio", cascade="all, delete-orphan")
    reports: Mapped[list["AIReport"]] = relationship(back_populates="portfolio", cascade="all, delete-orphan")
    profile: Mapped["PortfolioProfile | None"] = relationship(
        back_populates="portfolio",
        cascade="all, delete-orphan",
        uselist=False,
    )
    snapshots: Mapped[list["PortfolioDailySnapshot"]] = relationship(
        back_populates="portfolio",
        cascade="all, delete-orphan",
    )
    holding_snapshots: Mapped[list["HoldingDailySnapshot"]] = relationship(
        back_populates="portfolio",
        cascade="all, delete-orphan",
    )
    risk_events: Mapped[list["RiskEvent"]] = relationship(
        back_populates="portfolio",
        cascade="all, delete-orphan",
    )
    notifications: Mapped[list["Notification"]] = relationship(
        back_populates="portfolio",
        cascade="all, delete-orphan",
    )

    @property
    def portfolio_type(self) -> str | None:
        return self.profile.portfolio_type if self.profile else None

    @property
    def target_market(self) -> str | None:
        return self.profile.target_market if self.profile else None

    @property
    def investment_style(self) -> str | None:
        return self.profile.investment_style if self.profile else None

    @property
    def focus_tags(self) -> list[str]:
        return list(self.profile.focus_tags or []) if self.profile else []


class PortfolioProfile(Base):
    __tablename__ = "portfolio_profiles"

    portfolio_id: Mapped[str] = mapped_column(ForeignKey("portfolios.id"), primary_key=True)
    portfolio_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    target_market: Mapped[str | None] = mapped_column(String(50), nullable=True)
    investment_style: Mapped[str | None] = mapped_column(String(160), nullable=True)
    focus_tags: Mapped[list[str]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    portfolio: Mapped["Portfolio"] = relationship(back_populates="profile")


class Holding(Base):
    __tablename__ = "holdings"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    portfolio_id: Mapped[str] = mapped_column(ForeignKey("portfolios.id"), index=True)
    symbol: Mapped[str] = mapped_column(String(30), index=True)
    name: Mapped[str] = mapped_column(String(100))
    market: Mapped[str] = mapped_column(String(20))
    quantity: Mapped[float] = mapped_column(Float)
    cost_price: Mapped[float] = mapped_column(Float)
    buy_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    tag: Mapped[str | None] = mapped_column(String(50), nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    industry: Mapped[str | None] = mapped_column(String(50), nullable=True)
    volatility_level: Mapped[str | None] = mapped_column(String(20), nullable=True)
    is_core: Mapped[bool] = mapped_column(Boolean, default=False)
    manual_latest_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    manual_prev_close: Mapped[float | None] = mapped_column(Float, nullable=True)
    trade_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    portfolio: Mapped["Portfolio"] = relationship(back_populates="holdings")
    snapshots: Mapped[list["HoldingDailySnapshot"]] = relationship(
        back_populates="holding",
        cascade="all, delete-orphan",
    )
    risk_events: Mapped[list["RiskEvent"]] = relationship(back_populates="holding")


class AIReport(Base):
    __tablename__ = "ai_reports"
    __table_args__ = (UniqueConstraint("portfolio_id", "report_date", name="uq_portfolio_report_day"),)

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    portfolio_id: Mapped[str] = mapped_column(ForeignKey("portfolios.id"), index=True)
    report_date: Mapped[date] = mapped_column(Date, index=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    headline: Mapped[str] = mapped_column(String(160))
    summary: Mapped[str] = mapped_column(String(255))
    conclusion: Mapped[str] = mapped_column(Text)
    attribution: Mapped[list[str]] = mapped_column(JSON, default=list)
    structure_check: Mapped[list[str]] = mapped_column(JSON, default=list)
    risk_alerts: Mapped[list[str]] = mapped_column(JSON, default=list)
    tomorrow_focus: Mapped[list[str]] = mapped_column(JSON, default=list)
    one_line_suggestion: Mapped[str] = mapped_column(String(200))
    data_notes: Mapped[list[str]] = mapped_column(JSON, default=list)
    metrics: Mapped[dict] = mapped_column(JSON, default=dict)
    generation_mode: Mapped[str] = mapped_column(String(30), default="template")
    model_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    portfolio: Mapped["Portfolio"] = relationship(back_populates="reports")


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    portfolio_id: Mapped[str | None] = mapped_column(ForeignKey("portfolios.id"), nullable=True, index=True)
    category: Mapped[str] = mapped_column(String(30))
    title: Mapped[str] = mapped_column(String(120))
    body: Mapped[str] = mapped_column(String(255))
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    portfolio: Mapped["Portfolio"] = relationship(back_populates="notifications")


class UserCryptoHolding(Base):
    __tablename__ = "user_crypto_holdings"
    __table_args__ = (
        {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4"},
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    coingecko_id: Mapped[str] = mapped_column(String(50), index=True, nullable=False)
    symbol: Mapped[str] = mapped_column(String(20), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    amount: Mapped[float] = mapped_column(Numeric(24, 8), nullable=False)
    avg_cost_usd: Mapped[float] = mapped_column(Numeric(18, 4), nullable=False)
    remark: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

