from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..models import Holding, Portfolio, PriceSnapshot, SecurityPriceDaily
from ..repositories.market_repo import MarketRepository
from ..repositories.security_repo import SecurityRepository
from ..repositories.snapshot_repo import SnapshotRepository


def _parse_trade_date(value: str | date) -> date:
    if isinstance(value, date):
        return value
    text = str(value).strip()
    for fmt in ("%Y-%m-%d", "%Y%m%d"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"无法识别 trade_date: {value}")


def _round(value: float) -> float:
    return round(float(value), 4)


class PortfolioSnapshotService:
    def __init__(self, db: Session):
        self.db = db
        self.market_repo = MarketRepository(db)
        self.security_repo = SecurityRepository(db)
        self.snapshot_repo = SnapshotRepository(db)

    def _resolve_a_share_price_map(self, holdings: list[Holding], trade_date: date) -> dict[str, SecurityPriceDaily]:
        symbol_map = self.security_repo.get_active_security_by_symbol_map([item.symbol for item in holdings if item.market == "A股"])
        ts_codes = [security.ts_code for security in symbol_map.values()]
        daily_prices = self.market_repo.get_daily_prices_by_ts_codes(ts_codes, trade_date)
        result: dict[str, SecurityPriceDaily] = {}
        for symbol, security in symbol_map.items():
            daily = daily_prices.get(security.ts_code)
            if daily:
                result[symbol] = daily
        return result

    def build_daily_snapshot(self, portfolio_id: str, trade_date: str | date) -> dict:
        target_date = _parse_trade_date(trade_date)
        portfolio = self.db.scalars(
            select(Portfolio)
            .where(Portfolio.id == portfolio_id)
            .options(selectinload(Portfolio.holdings), selectinload(Portfolio.snapshots))
        ).first()
        if not portfolio:
            raise ValueError("Portfolio not found")

        price_map = self._resolve_a_share_price_map(portfolio.holdings, target_date)
        price_snapshot_map = {
            item.symbol: item
            for item in self.db.scalars(
                select(PriceSnapshot).where(
                    PriceSnapshot.trade_date == target_date,
                    PriceSnapshot.symbol.in_([holding.symbol for holding in portfolio.holdings]),
                )
            ).all()
        }

        rows_affected = 0
        holdings_payload: list[dict] = []
        total_value = 0.0
        total_cost = 0.0
        daily_pnl = 0.0
        total_pnl = 0.0
        industry_value_map: defaultdict[str, float] = defaultdict(float)

        for holding in portfolio.holdings:
            close_price = None
            prev_close = None
            if holding.market == "A股" and price_map.get(holding.symbol):
                daily = price_map[holding.symbol]
                close_price = float(daily.close_price or 0)
                prev_close = float(daily.pre_close_price or close_price or 0)
            elif price_snapshot_map.get(holding.symbol):
                snap = price_snapshot_map[holding.symbol]
                close_price = float(snap.close_price or 0)
                prev_close = float(snap.prev_close or close_price or 0)
            elif holding.manual_latest_price is not None:
                close_price = float(holding.manual_latest_price)
                prev_close = float(holding.manual_prev_close or holding.manual_latest_price)

            if close_price is None:
                continue

            quantity = max(float(holding.quantity), 0.0)
            market_value = quantity * close_price
            cost_value = quantity * float(holding.cost_price)
            holding_daily_pnl = (close_price - (prev_close or close_price)) * quantity
            holding_total_pnl = market_value - cost_value

            total_value += market_value
            total_cost += cost_value
            daily_pnl += holding_daily_pnl
            total_pnl += holding_total_pnl
            industry_value_map[(holding.industry or "未分类")] += market_value

            holdings_payload.append(
                {
                    "portfolio_id": portfolio.id,
                    "holding_id": holding.id,
                    "symbol": holding.symbol,
                    "trade_date": target_date,
                    "quantity": _round(quantity),
                    "cost_price": _round(holding.cost_price),
                    "close_price": _round(close_price),
                    "market_value": _round(market_value),
                    "position_ratio": 0.0,
                    "daily_pnl": _round(holding_daily_pnl),
                    "total_pnl": _round(holding_total_pnl),
                }
            )

        for payload in holdings_payload:
            payload["position_ratio"] = _round(payload["market_value"] / total_value) if total_value else 0.0
            self.snapshot_repo.upsert_holding_snapshot(payload)
            rows_affected += 1

        holdings_sorted = sorted(holdings_payload, key=lambda item: item["market_value"], reverse=True)
        top1_weight = holdings_sorted[0]["position_ratio"] if holdings_sorted else 0.0
        top3_weight = sum(item["position_ratio"] for item in holdings_sorted[:3]) if holdings_sorted else 0.0
        max_industry_exposure = max(industry_value_map.values(), default=0.0) / total_value if total_value else 0.0
        risk_score = min(
            100,
            round(top1_weight * 30 + top3_weight * 25 + max_industry_exposure * 20 + (15 if len(holdings_sorted) <= 2 and holdings_sorted else 0)),
        )

        self.snapshot_repo.upsert_portfolio_snapshot(
            {
                "portfolio_id": portfolio.id,
                "snapshot_date": target_date,
                "total_market_value": _round(total_value),
                "total_cost": _round(total_cost),
                "daily_pnl": _round(daily_pnl),
                "total_pnl": _round(total_pnl),
                "total_return": _round(total_pnl / total_cost) if total_cost else 0.0,
                "risk_score": int(risk_score),
                "concentration_top1": _round(top1_weight),
                "concentration_top3": _round(top3_weight),
                "summary": f"{portfolio.name} {target_date.isoformat()} 快照已生成",
            }
        )
        rows_affected += 1
        self.db.commit()
        return {
            "portfolio_id": portfolio.id,
            "trade_date": target_date.isoformat(),
            "holdings_count": len(holdings_payload),
            "rows_affected": rows_affected,
        }

    def build_all_daily_snapshots(self, trade_date: str | date) -> dict:
        target_date = _parse_trade_date(trade_date)
        portfolios = self.db.scalars(select(Portfolio).order_by(Portfolio.created_at.asc())).all()
        total_rows = 0
        total_portfolios = 0
        for portfolio in portfolios:
            result = self.build_daily_snapshot(portfolio.id, target_date)
            total_rows += int(result["rows_affected"])
            total_portfolios += 1
        return {
            "trade_date": target_date.isoformat(),
            "portfolio_count": total_portfolios,
            "rows_affected": total_rows,
        }

