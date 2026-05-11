from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..core.config import settings
from ..database import get_db
from ..models import Holding, Portfolio, User
from ..repositories.security_repo import SecurityRepository
from ..schemas import HoldingCreate, HoldingRead, HoldingUpdate, InstrumentSearchItem
from ..security import get_current_user
from ..services.market_data_service import MarketDataService

router = APIRouter(prefix="/api/holdings", tags=["holdings"])


def get_locked_market_for_target_market(target_market: str | None) -> str | None:
    mapping = {
        "A股": "A股",
        "港股": "港股",
        "美股": "美股",
        "基金": "基金",
        "加密货币": "加密货币",
    }
    return mapping.get((target_market or "").strip())


def validate_portfolio_holding_market(portfolio: Portfolio, market: str) -> None:
    locked_market = get_locked_market_for_target_market(portfolio.target_market)
    if locked_market and market != locked_market:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"当前组合目标市场为{portfolio.target_market}，新增持仓只能选择{locked_market}",
        )


def get_holding_or_404(db: Session, holding_id: str, user_id: str) -> Holding:
    holding = db.scalars(
        select(Holding)
        .where(Holding.id == holding_id)
        .join(Portfolio)
        .where(Portfolio.user_id == user_id)
        .options(selectinload(Holding.portfolio))
    ).first()
    if not holding:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Holding not found")
    return holding


def _resolve_industry_from_map(db: Session, symbol: str, market: str) -> str | None:
    if market not in {"港股", "美股"} or not symbol:
        return None
    repo = SecurityRepository(db)
    code = symbol.zfill(5) if market == "港股" else symbol
    industry_map = repo.get_industry_map_by_codes(market, [code])
    return industry_map.get(code)


def _try_backfill_holding_price(db: Session, holding: Holding) -> None:
    if holding.manual_latest_price is not None:
        return
    # A股依赖 Tushare；港股/美股/基金可走 akshare/yfinance，不强制 Tushare
    if holding.market == "A股" and not settings.tushare_enabled:
        return
    try:
        service = MarketDataService.for_backfill(db)
        service.backfill_holding_price(holding)
        db.commit()
        db.refresh(holding)
    except Exception:
        db.rollback()


@router.post("", response_model=HoldingRead, status_code=status.HTTP_201_CREATED)
def create_holding(
    payload: HoldingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> HoldingRead:
    portfolio = db.scalars(
        select(Portfolio).where(Portfolio.id == payload.portfolio_id, Portfolio.user_id == current_user.id)
    ).first()
    if not portfolio:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Portfolio not found")
    validate_portfolio_holding_market(portfolio, payload.market)

    existing = db.scalars(
        select(Holding).where(
            Holding.portfolio_id == payload.portfolio_id,
            Holding.symbol == payload.symbol,
            Holding.market == payload.market,
        )
    ).first()

    industry = payload.industry
    if not industry:
        industry = _resolve_industry_from_map(db, payload.symbol, payload.market)

    if existing:
        new_quantity = existing.quantity + payload.quantity
        if new_quantity <= 0:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Quantity must be positive")
        existing.cost_price = round(
            ((existing.quantity * existing.cost_price) + (payload.quantity * payload.cost_price)) / new_quantity,
            4,
        )
        existing.quantity = new_quantity
        existing.name = payload.name or existing.name
        existing.tag = payload.tag or existing.tag
        existing.note = payload.note or existing.note
        existing.industry = industry or existing.industry
        existing.volatility_level = payload.volatility_level or existing.volatility_level
        existing.is_core = payload.is_core or existing.is_core
        existing.manual_latest_price = payload.manual_latest_price
        existing.manual_prev_close = payload.manual_prev_close
        db.commit()
        db.refresh(existing)
        _try_backfill_holding_price(db, existing)
        return HoldingRead.model_validate(existing)

    create_data = payload.model_dump()
    if industry:
        create_data["industry"] = industry
    holding = Holding(**create_data)
    db.add(holding)
    db.commit()
    db.refresh(holding)
    _try_backfill_holding_price(db, holding)
    return HoldingRead.model_validate(holding)


@router.get("/instrument-search", response_model=list[InstrumentSearchItem])
def search_instruments(
    market: str = Query(...),
    query: str = Query(..., min_length=1),
    limit: int = Query(default=8, ge=1, le=20),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[InstrumentSearchItem]:
    del current_user
    items = SecurityRepository(db).search_master_instruments(market=market, keyword=query, limit=limit)
    return [InstrumentSearchItem(**item) for item in items]


@router.get("/{holding_id}", response_model=HoldingRead)
def get_holding(
    holding_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> HoldingRead:
    return HoldingRead.model_validate(get_holding_or_404(db, holding_id, current_user.id))


@router.put("/{holding_id}", response_model=HoldingRead)
def update_holding(
    holding_id: str,
    payload: HoldingUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> HoldingRead:
    holding = get_holding_or_404(db, holding_id, current_user.id)
    next_market = payload.market if payload.market is not None else holding.market
    validate_portfolio_holding_market(holding.portfolio, next_market)
    update_data = payload.model_dump(exclude_unset=True)
    if "industry" in update_data and not update_data["industry"]:
        resolved = _resolve_industry_from_map(db, payload.symbol or holding.symbol, next_market)
        if resolved:
            update_data["industry"] = resolved
    for field, value in update_data.items():
        setattr(holding, field, value)
    db.commit()
    db.refresh(holding)
    _try_backfill_holding_price(db, holding)
    return HoldingRead.model_validate(holding)


@router.delete("/{holding_id}", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
def delete_holding(
    holding_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Response:
    holding = get_holding_or_404(db, holding_id, current_user.id)
    db.delete(holding)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
