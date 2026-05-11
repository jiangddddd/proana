from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..database import get_db
from ..models import CryptoLatestQuote, Notification, Portfolio, User, UserCryptoHolding
from ..schemas import DashboardSummary, NotificationRead, PortfolioCard, PortfolioRead, WorkspacePortfolioCard
from ..security import get_current_user
from ..services.analysis import build_portfolio_analysis, build_report_list_item
from ..services.workspace import (
    TEMPLATE_CARDS,
    build_dashboard_selected_portfolio,
    build_quick_insights,
    build_settings_snapshot,
    build_workspace_portfolio_card,
    ensure_user_preferences,
)

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def get_dashboard_summary(
    selected_portfolio_id: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DashboardSummary:
    preferences = ensure_user_preferences(db, current_user)
    portfolios = db.scalars(
        select(Portfolio)
        .where(Portfolio.user_id == current_user.id)
        .options(
            selectinload(Portfolio.holdings),
            selectinload(Portfolio.reports),
            selectinload(Portfolio.profile),
            selectinload(Portfolio.snapshots),
            selectinload(Portfolio.holding_snapshots),
        )
        .order_by(Portfolio.created_at.desc())
    ).all()

    cards: list[PortfolioCard] = []
    total_assets = 0.0
    daily_pnl = 0.0
    total_pnl = 0.0
    total_holdings = 0
    weighted_risk = 0.0
    workspace_cards = []
    analysis_map: dict[str, dict] = {}
    latest_report_map = {}

    for portfolio in portfolios:
        analysis = build_portfolio_analysis(portfolio)
        analysis_map[portfolio.id] = analysis
        metrics = analysis["metrics"]
        latest_report = max(portfolio.reports, key=lambda item: item.report_date, default=None)
        latest_report_map[portfolio.id] = latest_report
        cards.append(
            PortfolioCard(
                portfolio=PortfolioRead.model_validate(portfolio),
                metrics=metrics,
                ai_summary=analysis["summary"],
                latest_report=build_report_list_item(latest_report) if latest_report else None,
            )
        )
        workspace_cards.append(build_workspace_portfolio_card(portfolio, analysis, latest_report))
        total_assets += metrics.total_market_value
        daily_pnl += metrics.daily_pnl
        total_pnl += metrics.total_pnl
        total_holdings += metrics.holdings_count
        weight = metrics.total_market_value if metrics.total_market_value else 1
        weighted_risk += metrics.risk_score * weight

    notifications = db.scalars(
        select(Notification)
        .join(Portfolio, Notification.portfolio_id == Portfolio.id, isouter=True)
        .where((Notification.portfolio_id.is_(None)) | (Portfolio.user_id == current_user.id))
        .order_by(Notification.created_at.desc())
        .limit(8)
    ).all()
    # 加密货币持仓汇总（计入美元资产）
    crypto_holdings = db.scalars(
        select(UserCryptoHolding).where(UserCryptoHolding.user_id == current_user.id)
    ).all()
    crypto_total_mv = 0.0
    crypto_total_cost = 0.0
    crypto_daily_pnl = 0.0
    if crypto_holdings:
        quote_map = {}
        cg_ids = [h.coingecko_id for h in crypto_holdings]
        if cg_ids:
            quotes = db.scalars(
                select(CryptoLatestQuote).where(CryptoLatestQuote.coingecko_id.in_(cg_ids))
            ).all()
            quote_map = {q.coingecko_id: q for q in quotes}
        for h in crypto_holdings:
            q = quote_map.get(h.coingecko_id)
            price = float(q.price_usd) if q and q.price_usd else float(h.avg_cost_usd)
            mv = float(h.amount) * price
            cost = float(h.amount) * float(h.avg_cost_usd)
            crypto_total_mv += mv
            crypto_total_cost += cost
            if q and q.change_24h_pct is not None:
                crypto_daily_pnl += mv * float(q.change_24h_pct) / 100
        crypto_total_pnl = crypto_total_mv - crypto_total_cost
        if crypto_total_mv > 0:
            workspace_cards.append(
                WorkspacePortfolioCard(
                    id="crypto",
                    name="我的加密组合",
                    tag="加密货币",
                    benchmark=None,
                    target_market="加密货币",
                    financing_liability=0,
                    value=round(crypto_total_mv, 2),
                    daily_pnl=round(crypto_daily_pnl, 2),
                    daily_pct=round((crypto_daily_pnl / crypto_total_mv * 100) if crypto_total_mv else 0, 2),
                    total_pct=round(((crypto_total_mv - crypto_total_cost) / crypto_total_cost * 100) if crypto_total_cost else 0, 2),
                    total_pnl=round(crypto_total_pnl, 2),
                    drawdown=0,
                    risk=50,
                    risk_label="中等",
                    summary="加密货币持仓汇总",
                    one_line=f"加密资产约 ${crypto_total_mv:,.2f}，今日浮盈 ${crypto_daily_pnl:,.2f}。",
                )
            )
            total_assets += crypto_total_mv
            daily_pnl += crypto_daily_pnl
            total_pnl += crypto_total_pnl
            total_holdings += len(crypto_holdings)

    average_risk = weighted_risk / total_assets if total_assets else 0
    selected_portfolio = next((item for item in portfolios if item.id == selected_portfolio_id), None) if selected_portfolio_id else None
    if not selected_portfolio and portfolios:
        selected_portfolio = portfolios[0]
    selected_payload = (
        build_dashboard_selected_portfolio(
            selected_portfolio,
            analysis_map[selected_portfolio.id],
            latest_report_map[selected_portfolio.id],
        )
        if selected_portfolio
        else None
    )
    db.commit()

    return DashboardSummary(
        total_assets=round(total_assets, 2),
        daily_pnl=round(daily_pnl, 2),
        total_pnl=round(total_pnl, 2),
        average_risk_score=round(average_risk, 1),
        total_holdings=total_holdings,
        portfolios=cards,
        notifications=[NotificationRead.model_validate(item) for item in notifications],
        selected_portfolio_id=selected_portfolio.id if selected_portfolio else None,
        selected_portfolio=selected_payload,
        workspace_portfolios=workspace_cards,
        quick_insights=build_quick_insights(selected_payload),
        template_cards=TEMPLATE_CARDS,
        settings_snapshot=build_settings_snapshot(preferences),
    )
