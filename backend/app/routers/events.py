from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..database import get_db
from ..models import Portfolio, RiskEvent, User
from ..schemas import RiskEventRead
from ..security import get_current_user

router = APIRouter(prefix="/api/events", tags=["events"])


def get_portfolio_or_404(db: Session, portfolio_id: str, user_id: str) -> Portfolio:
    portfolio = db.scalars(
        select(Portfolio)
        .where(Portfolio.id == portfolio_id, Portfolio.user_id == user_id)
        .options(selectinload(Portfolio.risk_events))
    ).first()
    if not portfolio:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Portfolio not found")
    return portfolio


@router.get("/{portfolio_id}", response_model=list[RiskEventRead])
def list_risk_events(
    portfolio_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[RiskEventRead]:
    _ = get_portfolio_or_404(db, portfolio_id, current_user.id)
    events = db.scalars(
        select(RiskEvent)
        .where(RiskEvent.portfolio_id == portfolio_id)
        .order_by(RiskEvent.event_date.desc(), RiskEvent.created_at.desc())
        .limit(50)
    ).all()
    return [RiskEventRead.model_validate(item) for item in events]
