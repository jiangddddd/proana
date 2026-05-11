from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import extract, select
from sqlalchemy.orm import Session, selectinload

from ..database import get_db
from ..models import BenchmarkInfo, Portfolio, PortfolioProfile, TradeCalendar, User
from ..schemas import PortfolioCard, PortfolioCreate, PortfolioDetailResponse, PortfolioRead, PortfolioUpdate, RiskEventRead
from ..security import get_current_user
from ..services.analysis import build_portfolio_analysis, build_report_list_item

router = APIRouter(prefix="/api/portfolios", tags=["portfolios"])


PROFILE_FIELDS = {"portfolio_type", "target_market", "investment_style", "focus_tags"}

# 市场 → 默认基准映射
DEFAULT_BENCHMARK_BY_MARKET: dict[str, str] = {
    "A股": "沪深300",
    "港股": "恒生科技指数",
    "美股": "纳斯达克100",
    "基金": "沪深300",
}


def _get_allowed_benchmarks(db: Session, target_market: str | None) -> list[str]:
    if not target_market:
        return []
    rows = db.scalars(
        select(BenchmarkInfo).where(BenchmarkInfo.market == target_market, BenchmarkInfo.is_active == True)
    ).all()
    return [r.name for r in rows]


def _validate_and_default_benchmark(db: Session, benchmark: str | None, target_market: str | None) -> str | None:
    """校验 benchmark 是否属于 target_market 的允许范围，不在则返回默认值。"""
    if not target_market:
        return benchmark
    allowed = _get_allowed_benchmarks(db, target_market)
    if benchmark and benchmark in allowed:
        return benchmark
    return DEFAULT_BENCHMARK_BY_MARKET.get(target_market)


def get_portfolio_with_relations_or_404(db: Session, portfolio_id: str, user_id: str) -> Portfolio:
    portfolio = db.scalars(
        select(Portfolio)
        .where(Portfolio.id == portfolio_id, Portfolio.user_id == user_id)
        .options(
            selectinload(Portfolio.holdings),
            selectinload(Portfolio.profile),
            selectinload(Portfolio.reports),
            selectinload(Portfolio.risk_events),
            selectinload(Portfolio.snapshots),
            selectinload(Portfolio.holding_snapshots),
        )
    ).first()
    if not portfolio:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Portfolio not found")
    return portfolio


def upsert_portfolio_profile(portfolio: Portfolio, profile_payload: dict) -> None:
    if not profile_payload:
        return

    profile = portfolio.profile
    if not profile:
        profile = PortfolioProfile(portfolio_id=portfolio.id)
        portfolio.profile = profile

    for field, value in profile_payload.items():
        setattr(profile, field, value)


@router.post("", response_model=PortfolioRead, status_code=status.HTTP_201_CREATED)
def create_portfolio(
    payload: PortfolioCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PortfolioRead:
    raw_payload = payload.model_dump()
    profile_payload = {field: raw_payload.pop(field) for field in PROFILE_FIELDS}
    if not raw_payload.get("tag") and profile_payload.get("portfolio_type"):
        raw_payload["tag"] = profile_payload["portfolio_type"]
    # 校验并设置默认基准
    target_market = profile_payload.get("target_market")
    raw_payload["benchmark"] = _validate_and_default_benchmark(db, raw_payload.get("benchmark"), target_market)
    portfolio = Portfolio(user_id=current_user.id, **raw_payload)
    db.add(portfolio)
    db.flush()
    upsert_portfolio_profile(portfolio, profile_payload)
    db.commit()
    db.refresh(portfolio)
    return PortfolioRead.model_validate(portfolio)


@router.get("", response_model=list[PortfolioCard])
def list_portfolios(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[PortfolioCard]:
    portfolios = db.scalars(
        select(Portfolio)
        .where(Portfolio.user_id == current_user.id)
        .options(
            selectinload(Portfolio.holdings),
            selectinload(Portfolio.profile),
            selectinload(Portfolio.reports),
            selectinload(Portfolio.snapshots),
            selectinload(Portfolio.holding_snapshots),
        )
        .order_by(Portfolio.created_at.desc())
    ).all()

    cards: list[PortfolioCard] = []
    for portfolio in portfolios:
        analysis = build_portfolio_analysis(portfolio)
        latest_report = max(portfolio.reports, key=lambda item: item.report_date, default=None)
        cards.append(
            PortfolioCard(
                portfolio=PortfolioRead.model_validate(portfolio),
                metrics=analysis["metrics"],
                ai_summary=analysis["summary"],
                latest_report=build_report_list_item(latest_report) if latest_report else None,
            )
        )
    return cards


@router.get("/{portfolio_id}", response_model=PortfolioDetailResponse)
def get_portfolio_detail(
    portfolio_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PortfolioDetailResponse:
    portfolio = get_portfolio_with_relations_or_404(db, portfolio_id, current_user.id)
    analysis = build_portfolio_analysis(portfolio)
    latest_report = max(portfolio.reports, key=lambda item: item.report_date, default=None)
    report_history = [
        build_report_list_item(item)
        for item in sorted(portfolio.reports, key=lambda item: item.report_date, reverse=True)
    ]

    return PortfolioDetailResponse(
        portfolio=PortfolioRead.model_validate(portfolio),
        metrics=analysis["metrics"],
        headline=analysis["headline"],
        summary=analysis["summary"],
        one_line=analysis["one_line"],
        drawdown=analysis["drawdown"],
        holdings=analysis["holdings"],
        position_distribution=analysis["position_distribution"],
        industry_distribution=analysis["industry_distribution"],
        performance_curve=analysis["performance_curve"],
        industry_data=analysis["industry_data"],
        performance_data=analysis["performance_data"],
        drawdown_data=analysis["drawdown_data"],
        attribution_data=analysis["attribution_data"],
        watch_items=analysis["watch_items"],
        report_sections=analysis["report_sections"],
        history_cards=analysis["history_cards"],
        risk_modules=analysis["risk_modules"],
        risk_events=[RiskEventRead.model_validate(item) for item in sorted(portfolio.risk_events, key=lambda row: row.event_date, reverse=True)],
        latest_report=latest_report,
        report_history=report_history,
    )


@router.put("/{portfolio_id}", response_model=PortfolioRead)
def update_portfolio(
    portfolio_id: str,
    payload: PortfolioUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PortfolioRead:
    portfolio = get_portfolio_with_relations_or_404(db, portfolio_id, current_user.id)
    update_payload = payload.model_dump(exclude_unset=True)
    profile_payload = {field: update_payload.pop(field) for field in list(update_payload.keys()) if field in PROFILE_FIELDS}
    if "portfolio_type" in profile_payload and "tag" not in update_payload and profile_payload["portfolio_type"]:
        update_payload["tag"] = profile_payload["portfolio_type"]
    # 校验基准：如果同时改了 market 或 benchmark，确保匹配
    target_market = profile_payload.get("target_market") or portfolio.target_market
    if "benchmark" in update_payload:
        update_payload["benchmark"] = _validate_and_default_benchmark(db, update_payload.get("benchmark"), target_market)
    for field, value in update_payload.items():
        setattr(portfolio, field, value)
    upsert_portfolio_profile(portfolio, profile_payload)
    db.commit()
    db.refresh(portfolio)
    return PortfolioRead.model_validate(portfolio)


@router.delete("/{portfolio_id}", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
def delete_portfolio(
    portfolio_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    portfolio = get_portfolio_with_relations_or_404(db, portfolio_id, current_user.id)
    db.delete(portfolio)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{portfolio_id}/trade-calendar")
def get_portfolio_trade_calendar(
    portfolio_id: str,
    year: int | None = Query(default=None),
    month: int | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[dict]:
    portfolio = get_portfolio_with_relations_or_404(db, portfolio_id, current_user.id)
    target_market = portfolio.target_market or "A股"

    exchange_map = {
        "A股": "SSE",
        "港股": "HK",
        "美股": "US",
        "基金": "SSE",
    }
    exchange = exchange_map.get(target_market, "SSE")

    now = date.today()
    query_year = year or now.year
    query_month = month or now.month

    rows = db.scalars(
        select(TradeCalendar)
        .where(
            TradeCalendar.exchange == exchange,
            extract("year", TradeCalendar.cal_date) == query_year,
            extract("month", TradeCalendar.cal_date) == query_month,
        )
        .order_by(TradeCalendar.cal_date)
    ).all()

    # 拉取该组合当月的每日盈亏快照
    from ..models import PortfolioDailySnapshot
    snapshot_rows = db.scalars(
        select(PortfolioDailySnapshot)
        .where(
            PortfolioDailySnapshot.portfolio_id == portfolio_id,
            extract("year", PortfolioDailySnapshot.snapshot_date) == query_year,
            extract("month", PortfolioDailySnapshot.snapshot_date) == query_month,
        )
    ).all()
    snapshot_map = {row.snapshot_date.isoformat(): row.daily_pnl for row in snapshot_rows}

    return [
        {
            "date": row.cal_date.isoformat(),
            "is_open": bool(row.is_open),
            "pretrade_date": row.pretrade_date.isoformat() if row.pretrade_date else None,
            "nexttrade_date": row.nexttrade_date.isoformat() if row.nexttrade_date else None,
            "daily_pnl": snapshot_map.get(row.cal_date.isoformat()),
        }
        for row in rows
    ]
