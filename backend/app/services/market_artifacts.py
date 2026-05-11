from __future__ import annotations

from datetime import date, datetime, time, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import HoldingDailySnapshot, Portfolio, PriceSnapshot, RiskEvent
from ..settings import settings


def _round_value(value: float | None) -> float | None:
    if value is None:
        return None
    return round(float(value), 4)


def _event_level_from_score(score: int) -> str:
    if score >= 85:
        return "high"
    if score >= 65:
        return "medium"
    return "low"


def _event_type_from_text(text: str) -> str:
    if "前三大持仓" in text or "第一大持仓" in text or "集中" in text:
        return "concentration"
    if "暴露" in text or "行业" in text or "主题" in text:
        return "industry_exposure"
    if "高波动" in text or "波动" in text:
        return "volatility"
    if "回撤" in text:
        return "drawdown"
    return "watch"


def _resolve_holding_reference(text: str, holdings: list[dict]) -> tuple[str | None, str | None]:
    for item in holdings:
        if item["symbol"] in text or item["name"] in text:
            return item["id"], item["symbol"]
    return None, None


def upsert_snapshot_artifacts(
    db: Session,
    portfolio: Portfolio,
    analysis: dict,
    trade_date: date,
) -> None:
    holdings = analysis.get("holdings", [])
    for item in holdings:
        price_snapshot = db.scalars(
            select(PriceSnapshot).where(
                PriceSnapshot.symbol == item["symbol"],
                PriceSnapshot.market == item["market"],
                PriceSnapshot.trade_date == trade_date,
            )
        ).first()
        price_values = {
            "open_price": _round_value(item.get("open_price")),
            "close_price": _round_value(item["current_price"]) or 0,
            "high_price": _round_value(item.get("high_price")),
            "low_price": _round_value(item.get("low_price")),
            "prev_close": _round_value(item["prev_close"]),
            "change_percent": _round_value(item["daily_change"]),
            "volume": item.get("volume"),
            "quote_source": item.get("quote_source"),
        }
        if price_snapshot:
            for field, value in price_values.items():
                setattr(price_snapshot, field, value)
        else:
            db.add(
                PriceSnapshot(
                    symbol=item["symbol"],
                    market=item["market"],
                    trade_date=trade_date,
                    **price_values,
                )
            )

        holding_snapshot = db.scalars(
            select(HoldingDailySnapshot).where(
                HoldingDailySnapshot.holding_id == item["id"],
                HoldingDailySnapshot.trade_date == trade_date,
            )
        ).first()
        holding_values = {
            "portfolio_id": portfolio.id,
            "symbol": item["symbol"],
            "quantity": _round_value(item["quantity"]) or 0,
            "cost_price": _round_value(item["cost_price"]) or 0,
            "close_price": _round_value(item["current_price"]) or 0,
            "market_value": _round_value(item["market_value"]) or 0,
            "position_ratio": _round_value(item["position_ratio"]) or 0,
            "daily_pnl": _round_value(item["daily_pnl"]) or 0,
            "total_pnl": _round_value(item["total_pnl"]) or 0,
        }
        if holding_snapshot:
            for field, value in holding_values.items():
                setattr(holding_snapshot, field, value)
        else:
            db.add(
                HoldingDailySnapshot(
                    holding_id=item["id"],
                    trade_date=trade_date,
                    **holding_values,
                )
            )


def replace_risk_events(
    db: Session,
    portfolio: Portfolio,
    analysis: dict,
    trade_date: date,
) -> None:
    day_start = datetime.combine(trade_date, time.min)
    window_end = day_start + timedelta(days=max(settings.event_data_lookahead_days, 1) + 1)
    existing_events = db.scalars(
        select(RiskEvent).where(
            RiskEvent.portfolio_id == portfolio.id,
            RiskEvent.event_date >= day_start,
            RiskEvent.event_date < window_end,
        )
    ).all()
    for event in existing_events:
        db.delete(event)

    score = analysis["metrics"].risk_score
    holdings = analysis.get("holdings", [])
    watch_items = analysis.get("watch_items", [])
    risk_flags = analysis.get("risk_flags", [])
    external_events = analysis.get("external_events", [])
    event_level = _event_level_from_score(score)

    if score >= 70:
        db.add(
            RiskEvent(
                portfolio_id=portfolio.id,
                event_type="risk_score",
                event_level=event_level,
                title=f"{portfolio.name} 风险评分升高",
                content=f"当前风险评分为 {score} 分，说明组合的结构风险已经进入需要重点跟踪的区间。",
                event_date=day_start,
            )
        )

    for index, text in enumerate(risk_flags[:4], start=1):
        holding_id, symbol = _resolve_holding_reference(text, holdings)
        db.add(
            RiskEvent(
                portfolio_id=portfolio.id,
                holding_id=holding_id,
                symbol=symbol,
                event_type=_event_type_from_text(text),
                event_level=event_level if index == 1 else ("medium" if score >= 60 else "low"),
                title=f"{portfolio.name} 风险提示 {index}",
                content=text,
                event_date=day_start + timedelta(minutes=index),
            )
        )

    for index, item in enumerate(watch_items[:3], start=10):
        holding_id, symbol = _resolve_holding_reference(item.title, holdings)
        db.add(
            RiskEvent(
                portfolio_id=portfolio.id,
                holding_id=holding_id,
                symbol=symbol,
                event_type="watch_item",
                event_level="medium",
                title=item.title,
                content=item.desc,
                event_date=day_start + timedelta(minutes=index),
            )
        )

    for index, event in enumerate(external_events[:8], start=30):
        event_date = datetime.fromisoformat(event["event_date"]) if isinstance(event.get("event_date"), str) else day_start
        db.add(
            RiskEvent(
                portfolio_id=portfolio.id,
                holding_id=event.get("holding_id"),
                symbol=event.get("symbol"),
                event_type=event.get("event_type", "event_calendar"),
                event_level=event.get("event_level", "medium"),
                title=event.get("title", f"{portfolio.name} 事件提醒"),
                content=event.get("content", ""),
                event_date=event_date + timedelta(minutes=index),
            )
        )
