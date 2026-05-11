from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, JSON, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, new_id, utcnow


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    mobile: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    nickname: Mapped[str] = mapped_column(String(50))
    password_hash: Mapped[str] = mapped_column(String(255))
    timezone: Mapped[str] = mapped_column(String(50), default="Asia/Shanghai")
    status: Mapped[str] = mapped_column(String(20), default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    portfolios: Mapped[list["Portfolio"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    sessions: Mapped[list["AuthSession"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    preferences: Mapped["UserPreference | None"] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        uselist=False,
    )
    wechat_identities: Mapped[list["WechatIdentity"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )


class AuthSession(Base):
    __tablename__ = "auth_sessions"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    user_agent: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    last_used_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    user: Mapped["User"] = relationship(back_populates="sessions")


class UserPreference(Base):
    __tablename__ = "user_preferences"

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    report_style: Mapped[str] = mapped_column(String(120), default="专业、克制、结论优先")
    report_schedule: Mapped[str] = mapped_column(String(120), default="收盘后生成每日主报告")
    report_focus: Mapped[list[str]] = mapped_column(
        JSON,
        default=lambda: ["集中度", "回撤", "财报", "宏观数据"],
    )
    notification_inbox_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    notification_risk_level: Mapped[str] = mapped_column(String(50), default="仅高优先级")
    notification_digest_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    default_benchmarks: Mapped[str] = mapped_column(String(80), default="QQQ / SPY")
    default_risk_profile: Mapped[str] = mapped_column(String(50), default="成长型")
    default_language: Mapped[str] = mapped_column(String(30), default="中文")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    user: Mapped["User"] = relationship(back_populates="preferences")


class WechatIdentity(Base):
    __tablename__ = "wechat_identities"
    __table_args__ = (
        UniqueConstraint("appid", "openid", name="uq_wechat_identities_appid_openid"),
    )

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=new_id)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    appid: Mapped[str] = mapped_column(String(64), index=True)
    openid: Mapped[str] = mapped_column(String(80), index=True)
    unionid: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    session_key_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    nickname: Mapped[str | None] = mapped_column(String(80), nullable=True)
    avatar_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    raw_profile: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    bind_status: Mapped[str] = mapped_column(String(20), default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    user: Mapped["User"] = relationship(back_populates="wechat_identities")
