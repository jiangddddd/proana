from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..database import get_db
from ..models import AIReport, Notification, Portfolio, PortfolioDailySnapshot, User
from ..schemas import HistoryResponse, PortfolioRead, ReportListItem, ReportRead, RiskEventRead
from ..security import get_current_user
from ..services.market_artifacts import replace_risk_events, upsert_snapshot_artifacts
from ..services.analysis import build_portfolio_analysis, build_report_list_item, build_snapshot_point
from ..services.event_data import attach_event_signals
from ..services.reporting import generate_report_payload

router = APIRouter(prefix="/api/reports", tags=["reports"])


def get_portfolio_or_404(db: Session, portfolio_id: str, user_id: str) -> Portfolio:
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


def get_report_or_404(db: Session, report_id: str, user_id: str) -> AIReport:
    report = db.scalars(
        select(AIReport)
        .where(AIReport.id == report_id)
        .join(Portfolio)
        .where(Portfolio.user_id == user_id)
        .options(selectinload(AIReport.portfolio))
    ).first()
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")
    return report


@router.post("/generate/{portfolio_id}", response_model=ReportRead)
def generate_report(
    portfolio_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ReportRead:
    portfolio = get_portfolio_or_404(db, portfolio_id, current_user.id)
    analysis = build_portfolio_analysis(portfolio)
    today = date.today()
    analysis = attach_event_signals(portfolio, analysis, today)
    payload = generate_report_payload(portfolio, analysis)

    report = db.scalars(
        select(AIReport).where(AIReport.portfolio_id == portfolio_id, AIReport.report_date == today)
    ).first()
    if report:
        report.version += 1
        for field, value in payload.items():
            setattr(report, field, value)
    else:
        report = AIReport(portfolio_id=portfolio_id, report_date=today, version=1, **payload)
        db.add(report)

    snapshot = db.scalars(
        select(PortfolioDailySnapshot).where(
            PortfolioDailySnapshot.portfolio_id == portfolio_id,
            PortfolioDailySnapshot.snapshot_date == today,
        )
    ).first()
    metrics = analysis["metrics"]
    snapshot_values = {
        "total_market_value": metrics.total_market_value,
        "total_cost": metrics.total_cost,
        "daily_pnl": metrics.daily_pnl,
        "total_pnl": metrics.total_pnl,
        "total_return": metrics.total_return,
        "risk_score": metrics.risk_score,
        "concentration_top1": metrics.top1_ratio,
        "concentration_top3": metrics.top3_ratio,
        "summary": payload["summary"],
    }
    if snapshot:
        for field, value in snapshot_values.items():
            setattr(snapshot, field, value)
    else:
        snapshot = PortfolioDailySnapshot(portfolio_id=portfolio_id, snapshot_date=today, **snapshot_values)
        db.add(snapshot)

    upsert_snapshot_artifacts(db, portfolio, analysis, today)
    replace_risk_events(db, portfolio, analysis, today)

    db.add(
        Notification(
            portfolio_id=portfolio_id,
            category="report",
            title=f"{portfolio.name} 日报已生成",
            body=payload["headline"],
        )
    )
    if metrics.risk_score >= 70:
        db.add(
            Notification(
                portfolio_id=portfolio_id,
                category="risk",
                title=f"{portfolio.name} 风险评分升高",
                body=f"当前风险评分为 {metrics.risk_score} 分，建议优先检查集中度、主题暴露和高波动敞口。",
            )
        )
    for event in analysis.get("external_events", [])[:2]:
        if event.get("event_level") != "high":
            continue
        db.add(
            Notification(
                portfolio_id=portfolio_id,
                category="event",
                title=event.get("title", f"{portfolio.name} 事件提醒"),
                body=str(event.get("content", ""))[:255],
            )
        )

    db.commit()
    db.refresh(report)
    return ReportRead.model_validate(report)


@router.get("/{portfolio_id}", response_model=list[ReportListItem])
def list_reports(
    portfolio_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ReportListItem]:
    _ = get_portfolio_or_404(db, portfolio_id, current_user.id)
    reports = db.scalars(
        select(AIReport).where(AIReport.portfolio_id == portfolio_id).order_by(AIReport.report_date.desc())
    ).all()
    return [ReportListItem(**build_report_list_item(item)) for item in reports]


@router.get("/detail/{report_id}", response_model=ReportRead)
def get_report_detail(
    report_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ReportRead:
    report = get_report_or_404(db, report_id, current_user.id)
    return ReportRead.model_validate(report)


@router.get("/history/{portfolio_id}", response_model=HistoryResponse)
def get_history(
    portfolio_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> HistoryResponse:
    portfolio = get_portfolio_or_404(db, portfolio_id, current_user.id)
    snapshots = sorted(portfolio.snapshots, key=lambda item: item.snapshot_date)
    reports = sorted(portfolio.reports, key=lambda item: item.report_date, reverse=True)

    return HistoryResponse(
        portfolio=PortfolioRead.model_validate(portfolio),
        snapshots=[build_snapshot_point(item) for item in snapshots],
        reports=[ReportListItem(**build_report_list_item(item)) for item in reports],
        risk_events=[RiskEventRead.model_validate(item) for item in sorted(portfolio.risk_events, key=lambda row: row.event_date, reverse=True)],
    )
