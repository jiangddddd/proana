from __future__ import annotations

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class UserProfile(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    mobile: str
    nickname: str
    timezone: str
    status: str
    created_at: datetime


class RegisterRequest(BaseModel):
    mobile: str
    password: str
    nickname: str
    timezone: str = "Asia/Shanghai"


class LoginRequest(BaseModel):
    mobile: str
    password: str


class AuthResponse(BaseModel):
    token: str
    token_type: str = "Bearer"
    expires_at: datetime
    user: UserProfile


class WechatLoginRequest(BaseModel):
    code: str
    nickname: str | None = None
    avatar_url: str | None = None
    encrypted_phone_data: str | None = None
    encrypted_phone_iv: str | None = None


class WechatAuthResponse(AuthResponse):
    is_new_user: bool = False
    openid_bound: bool = True


class PortfolioCreate(BaseModel):
    name: str
    tag: str | None = None
    benchmark: str | None = None
    risk_preference: str | None = None
    financing_liability: float = 0
    description: str | None = None
    portfolio_type: str | None = None
    target_market: str | None = None
    investment_style: str | None = None
    focus_tags: list[str] = Field(default_factory=list)


class PortfolioUpdate(BaseModel):
    name: str | None = None
    tag: str | None = None
    benchmark: str | None = None
    risk_preference: str | None = None
    financing_liability: float | None = None
    description: str | None = None
    portfolio_type: str | None = None
    target_market: str | None = None
    investment_style: str | None = None
    focus_tags: list[str] | None = None


class PortfolioRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    tag: str | None
    benchmark: str | None
    risk_preference: str | None
    financing_liability: float = 0
    description: str | None
    portfolio_type: str | None = None
    target_market: str | None = None
    investment_style: str | None = None
    focus_tags: list[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class HoldingCreate(BaseModel):
    portfolio_id: str
    symbol: str
    name: str
    market: str
    quantity: float = Field(gt=0)
    cost_price: float = Field(gt=0)
    buy_date: date | None = None
    tag: str | None = None
    note: str | None = None
    industry: str | None = None
    volatility_level: str | None = None
    is_core: bool = False
    manual_latest_price: float | None = None
    manual_prev_close: float | None = None
    trade_date: date | None = None


class HoldingUpdate(BaseModel):
    symbol: str | None = None
    name: str | None = None
    market: str | None = None
    quantity: float | None = Field(default=None, gt=0)
    cost_price: float | None = Field(default=None, gt=0)
    buy_date: date | None = None
    tag: str | None = None
    note: str | None = None
    industry: str | None = None
    volatility_level: str | None = None
    is_core: bool | None = None
    manual_latest_price: float | None = None
    manual_prev_close: float | None = None
    trade_date: date | None = None


class HoldingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    portfolio_id: str
    symbol: str
    name: str
    market: str
    quantity: float
    cost_price: float
    buy_date: date | None
    tag: str | None
    note: str | None
    industry: str | None
    volatility_level: str | None
    is_core: bool
    manual_latest_price: float | None
    manual_prev_close: float | None
    trade_date: date | None


class InstrumentSearchItem(BaseModel):
    symbol: str
    ts_code: str
    name: str
    market: str
    exchange: str | None = None
    industry: str | None = None
    source: str | None = None


class EnrichedHolding(BaseModel):
    id: str
    portfolio_id: str
    symbol: str
    name: str
    market: str
    quantity: float
    cost_price: float
    current_price: float
    prev_close: float
    quote_source: str
    market_value: float
    daily_pnl: float
    total_pnl: float
    total_return: float
    position_ratio: float
    daily_change: float
    buy_date: date | None = None
    tag: str | None = None
    note: str | None = None
    industry: str | None = None
    volatility_level: str | None = None
    is_core: bool = False
    trade_date: date | None = None


class PriceSnapshotRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    symbol: str
    market: str
    trade_date: date
    open_price: float | None = None
    close_price: float
    high_price: float | None = None
    low_price: float | None = None
    prev_close: float | None = None
    change_percent: float | None = None
    volume: int | None = None
    quote_source: str | None = None
    created_at: datetime


class HoldingSnapshotRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    portfolio_id: str
    holding_id: str
    symbol: str
    trade_date: date
    quantity: float
    cost_price: float
    close_price: float
    market_value: float
    position_ratio: float
    daily_pnl: float
    total_pnl: float
    created_at: datetime


class RiskEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    portfolio_id: str
    holding_id: str | None = None
    symbol: str | None = None
    event_type: str
    event_level: str
    title: str
    content: str
    event_date: datetime
    status: str
    created_at: datetime


class ChartSlice(BaseModel):
    label: str
    value: float
    ratio: float


class SeriesPoint(BaseModel):
    label: str
    value: float


class TrendPoint(BaseModel):
    date: str
    value: float
    risk_score: int | None = None
    return_pct: float | None = None
    benchmark_return_pct: float | None = None


class WatchItem(BaseModel):
    title: str
    desc: str
    type: str


class ReportSectionBlock(BaseModel):
    title: str
    content: str


class HistoryCard(BaseModel):
    report_id: str | None = None
    date: str
    tone: str
    score: int
    title: str
    text: str


class RiskModule(BaseModel):
    title: str
    score: int
    desc: str
    action: str


class TemplateCard(BaseModel):
    name: str
    desc: str
    tag: str


class SettingItem(BaseModel):
    label: str
    value: str


class SettingGroup(BaseModel):
    title: str
    items: list[SettingItem] = Field(default_factory=list)


class SettingsSnapshot(BaseModel):
    report_style: str
    report_schedule: str
    report_focus: list[str] = Field(default_factory=list)
    notification_inbox_enabled: bool = True
    notification_risk_level: str
    notification_digest_enabled: bool = True
    default_benchmarks: str
    default_risk_profile: str
    default_language: str
    high_priority_rules: str
    groups: list[SettingGroup] = Field(default_factory=list)


class SettingsUpdateRequest(BaseModel):
    report_style: str | None = None
    report_schedule: str | None = None
    report_focus: list[str] | None = None
    notification_inbox_enabled: bool | None = None
    notification_risk_level: str | None = None
    notification_digest_enabled: bool | None = None
    default_benchmarks: str | None = None
    default_risk_profile: str | None = None
    default_language: str | None = None


class PortfolioMetrics(BaseModel):
    total_market_value: float = 0
    total_cost: float = 0
    daily_pnl: float = 0
    total_pnl: float = 0
    total_return: float = 0
    daily_return: float = 0
    weekly_return: float = 0
    max_drawdown: float = 0
    holdings_count: int = 0
    risk_score: int = 0
    risk_label: str = "待分析"
    top1_ratio: float = 0
    top3_ratio: float = 0
    max_industry_ratio: float = 0
    high_volatility_ratio: float = 0
    data_quality_notes: list[str] = Field(default_factory=list)


class ReportListItem(BaseModel):
    id: str
    portfolio_id: str
    report_date: date
    headline: str
    summary: str
    risk_score: int
    tone: str | None = None
    text: str | None = None
    generation_mode: str = "template"
    model_name: str | None = None
    created_at: datetime


class ReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    portfolio_id: str
    report_date: date
    version: int
    headline: str
    summary: str
    conclusion: str
    attribution: list[str] = Field(default_factory=list)
    structure_check: list[str] = Field(default_factory=list)
    risk_alerts: list[str] = Field(default_factory=list)
    tomorrow_focus: list[str] = Field(default_factory=list)
    one_line_suggestion: str
    data_notes: list[str] = Field(default_factory=list)
    metrics: dict[str, Any] = Field(default_factory=dict)
    generation_mode: str = "template"
    model_name: str | None = None
    created_at: datetime
    updated_at: datetime


class NotificationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    portfolio_id: str | None
    category: str
    title: str
    body: str
    is_read: bool
    created_at: datetime


class PortfolioCard(BaseModel):
    portfolio: PortfolioRead
    metrics: PortfolioMetrics
    ai_summary: str
    latest_report: ReportListItem | None = None


class WorkspacePortfolioCard(BaseModel):
    id: str
    name: str
    tag: str | None = None
    benchmark: str | None = None
    target_market: str | None = None
    financing_liability: float = 0
    value: float
    daily_pnl: float
    daily_pct: float
    total_pct: float
    total_pnl: float
    drawdown: float
    risk: int
    risk_label: str
    summary: str
    one_line: str
    latest_report_id: str | None = None
    latest_report_headline: str | None = None


class DashboardSelectedPortfolio(WorkspacePortfolioCard):
    performance_data: list[SeriesPoint] = Field(default_factory=list)
    watch_items: list[WatchItem] = Field(default_factory=list)


class PortfolioDetailResponse(BaseModel):
    portfolio: PortfolioRead
    metrics: PortfolioMetrics
    headline: str = ""
    summary: str = ""
    one_line: str = ""
    drawdown: float = 0
    holdings: list[EnrichedHolding] = Field(default_factory=list)
    position_distribution: list[ChartSlice] = Field(default_factory=list)
    industry_distribution: list[ChartSlice] = Field(default_factory=list)
    performance_curve: list[TrendPoint] = Field(default_factory=list)
    industry_data: list[SeriesPoint] = Field(default_factory=list)
    performance_data: list[SeriesPoint] = Field(default_factory=list)
    drawdown_data: list[SeriesPoint] = Field(default_factory=list)
    attribution_data: list[SeriesPoint] = Field(default_factory=list)
    watch_items: list[WatchItem] = Field(default_factory=list)
    report_sections: list[ReportSectionBlock] = Field(default_factory=list)
    history_cards: list[HistoryCard] = Field(default_factory=list)
    risk_modules: list[RiskModule] = Field(default_factory=list)
    risk_events: list[RiskEventRead] = Field(default_factory=list)
    latest_report: ReportRead | None = None
    report_history: list[ReportListItem] = Field(default_factory=list)


class DashboardSummary(BaseModel):
    total_assets: float
    daily_pnl: float
    total_pnl: float
    average_risk_score: float
    total_holdings: int
    portfolios: list[PortfolioCard] = Field(default_factory=list)
    notifications: list[NotificationRead] = Field(default_factory=list)
    selected_portfolio_id: str | None = None
    selected_portfolio: DashboardSelectedPortfolio | None = None
    workspace_portfolios: list[WorkspacePortfolioCard] = Field(default_factory=list)
    quick_insights: list[str] = Field(default_factory=list)
    template_cards: list[TemplateCard] = Field(default_factory=list)
    settings_snapshot: SettingsSnapshot | None = None


class HistoryResponse(BaseModel):
    portfolio: PortfolioRead
    snapshots: list[TrendPoint] = Field(default_factory=list)
    reports: list[ReportListItem] = Field(default_factory=list)
    risk_events: list[RiskEventRead] = Field(default_factory=list)


class SnapshotBundleResponse(BaseModel):
    portfolio: PortfolioRead
    portfolio_snapshots: list[TrendPoint] = Field(default_factory=list)
    holding_snapshots: list[HoldingSnapshotRead] = Field(default_factory=list)
    price_snapshots: list[PriceSnapshotRead] = Field(default_factory=list)
