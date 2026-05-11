from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, datetime, time, timedelta
from typing import Any

import httpx

from ..models import Portfolio
from ..schemas import WatchItem
from ..settings import settings
from .market_data import normalize_symbol


@dataclass
class CalendarEvent:
    event_type: str
    event_level: str
    title: str
    content: str
    event_date: datetime
    symbol: str | None = None
    holding_id: str | None = None
    source: str = "fmp"


COUNTRY_SCOPE = {
    "A股": {"CN", "US"},
    "港股": {"HK", "CN", "US"},
    "美股": {"US"},
}
IMPACT_LEVEL_MAP = {
    "high": "high",
    "medium": "medium",
    "low": "low",
}


def _parse_event_datetime(raw_value: str | None) -> datetime | None:
    if not raw_value:
        return None

    cleaned = raw_value.replace("Z", "+00:00")
    for parser in (datetime.fromisoformat,):
        try:
            parsed = parser(cleaned)
            if parsed.tzinfo is not None:
                return parsed.replace(tzinfo=None)
            return parsed
        except ValueError:
            pass

    for pattern in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            parsed = datetime.strptime(raw_value, pattern)
            if pattern == "%Y-%m-%d":
                return datetime.combine(parsed.date(), time(hour=9))
            return parsed
        except ValueError:
            continue
    return None


def _impact_to_level(raw_value: str | None) -> str:
    if not raw_value:
        return "medium"
    return IMPACT_LEVEL_MAP.get(raw_value.strip().lower(), "medium")


def _format_metric_value(value: Any) -> str | None:
    if value in (None, "", "None"):
        return None
    if isinstance(value, float):
        return f"{value:.2f}"
    return str(value)


def _dedupe_text_list(items: list[str]) -> list[str]:
    seen: set[str] = set()
    output: list[str] = []
    for item in items:
        if item and item not in seen:
            seen.add(item)
            output.append(item)
    return output


def _request_fmp(endpoint: str, params: dict[str, Any]) -> list[dict[str, Any]]:
    if not settings.event_data_api_key:
        raise ValueError("未配置 EVENT_DATA_API_KEY")

    response = httpx.get(
        f"{settings.event_data_base_url.rstrip('/')}/{endpoint.lstrip('/')}",
        params=params | {"apikey": settings.event_data_api_key},
        timeout=settings.event_data_timeout,
    )
    response.raise_for_status()
    payload = response.json()
    return payload if isinstance(payload, list) else []


def _build_holding_lookup(holdings: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    lookup: dict[str, dict[str, Any]] = {}
    for holding in holdings:
        normalized = normalize_symbol(holding["symbol"], holding["market"])
        lookup[normalized.upper()] = holding
        lookup[holding["symbol"].upper()] = holding
    return lookup


def _build_country_scope(portfolio: Portfolio, holdings: list[dict[str, Any]]) -> set[str]:
    countries: set[str] = set()
    for holding in holdings:
        countries.update(COUNTRY_SCOPE.get(holding["market"], set()))
    for market in portfolio.focus_tags:
        countries.update(COUNTRY_SCOPE.get(market, set()))
    return countries or {"US"}


def _build_earnings_content(item: dict[str, Any], holding: dict[str, Any]) -> str:
    segments = [f"{holding['name']} 预计在 {item.get('date', '近期')} 披露财报。"]
    if item.get("time"):
        segments.append(f"披露时段：{item['time']}。")
    if _format_metric_value(item.get("epsEstimated")):
        segments.append(f"预期 EPS：{_format_metric_value(item.get('epsEstimated'))}。")
    if _format_metric_value(item.get("revenueEstimated")):
        segments.append(f"预期营收：{_format_metric_value(item.get('revenueEstimated'))}。")
    return "".join(segments)


def _build_macro_content(item: dict[str, Any]) -> str:
    segments = [f"{item.get('country', '相关市场')} 即将公布 {item.get('event', '宏观数据')}。"]
    if _format_metric_value(item.get("previous")):
        segments.append(f"前值：{_format_metric_value(item.get('previous'))}。")
    if _format_metric_value(item.get("estimate")):
        segments.append(f"预期：{_format_metric_value(item.get('estimate'))}。")
    if _format_metric_value(item.get("actual")):
        segments.append(f"实际：{_format_metric_value(item.get('actual'))}。")
    return "".join(segments)


def fetch_portfolio_calendar_events(
    portfolio: Portfolio,
    holdings: list[dict[str, Any]],
    as_of: date,
) -> tuple[list[CalendarEvent], list[str]]:
    if not settings.event_data_enabled:
        return [], []
    if settings.event_data_provider != "fmp":
        return [], [f"当前事件源 {settings.event_data_provider} 尚未接入，已跳过真实事件拉取。"]

    holding_lookup = _build_holding_lookup(holdings)
    normalized_symbols = {normalize_symbol(item["symbol"], item["market"]).upper() for item in holdings}
    if not normalized_symbols:
        return [], []

    start = as_of.isoformat()
    end = (as_of + timedelta(days=max(settings.event_data_lookahead_days, 1))).isoformat()
    notes: list[str] = []
    events: list[CalendarEvent] = []

    try:
        earnings_rows = _request_fmp(
            "earnings-calendar",
            {
                "from": start,
                "to": end,
            },
        )
        for item in earnings_rows:
            symbol = str(item.get("symbol") or "").upper()
            holding = holding_lookup.get(symbol)
            if not holding and symbol not in normalized_symbols:
                continue
            holding = holding or holding_lookup.get(symbol) or {}
            event_date = _parse_event_datetime(item.get("date"))
            if not event_date:
                continue
            position_ratio = float(holding.get("position_ratio", 0) or 0)
            event_level = "high" if holding.get("is_core") or position_ratio >= 0.18 else "medium"
            events.append(
                CalendarEvent(
                    event_type="earnings",
                    event_level=event_level,
                    title=f"{holding.get('name', symbol)} 临近财报",
                    content=_build_earnings_content(item, holding or {"name": symbol}),
                    event_date=event_date,
                    symbol=holding.get("symbol") if holding else symbol,
                    holding_id=holding.get("id") if holding else None,
                )
            )
    except (httpx.HTTPError, ValueError) as exc:
        notes.append(f"财报事件拉取失败，已跳过真实财报提醒：{exc}")

    countries = _build_country_scope(portfolio, holdings)
    try:
        macro_rows = _request_fmp(
            "economic-calendar",
            {
                "from": start,
                "to": end,
            },
        )
        for item in macro_rows:
            country = str(item.get("country") or "").upper()
            if country and country not in countries:
                continue
            impact = _impact_to_level(item.get("impact"))
            if impact == "low":
                continue
            event_date = _parse_event_datetime(item.get("date"))
            if not event_date:
                continue
            title_prefix = country or "宏观"
            events.append(
                CalendarEvent(
                    event_type="macro",
                    event_level=impact,
                    title=f"{title_prefix} 宏观事件：{item.get('event', '重点数据发布')}",
                    content=_build_macro_content(item),
                    event_date=event_date,
                )
            )
    except (httpx.HTTPError, ValueError) as exc:
        notes.append(f"宏观事件拉取失败，已跳过真实宏观提醒：{exc}")

    deduped: list[CalendarEvent] = []
    seen_keys: set[tuple[str, str | None, datetime, str]] = set()
    for event in sorted(events, key=lambda item: (item.event_date, item.title)):
        key = (event.event_type, event.symbol, event.event_date, event.title)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        deduped.append(event)
    return deduped[:12], _dedupe_text_list(notes)


def attach_event_signals(
    portfolio: Portfolio,
    analysis: dict[str, Any],
    as_of: date,
) -> dict[str, Any]:
    events, notes = fetch_portfolio_calendar_events(portfolio, analysis.get("holdings", []), as_of)
    if notes:
        merged_notes = _dedupe_text_list(list(analysis.get("data_quality_notes", [])) + notes)
        analysis["data_quality_notes"] = merged_notes
        metrics = analysis.get("metrics")
        if metrics is not None:
            metrics.data_quality_notes = merged_notes

    serialized_events = []
    for event in events:
        payload = asdict(event)
        payload["event_date"] = event.event_date.isoformat()
        serialized_events.append(payload)
    analysis["external_events"] = serialized_events
    if not events:
        return analysis

    risk_flags = list(analysis.get("risk_flags", []))
    watch_items = list(analysis.get("watch_items", []))

    for event in events[:3]:
        if event.event_type == "earnings":
            risk_flags.append(f"{event.title}，{event.content}")
            watch_items.append(
                WatchItem(
                    title=event.title,
                    desc=event.content,
                    type="财报事件",
                )
            )
        elif event.event_level == "high":
            risk_flags.append(f"{event.title}，{event.content}")
            watch_items.append(
                WatchItem(
                    title=event.title,
                    desc=event.content,
                    type="宏观事件",
                )
            )

    analysis["risk_flags"] = _dedupe_text_list(risk_flags)[:8]
    analysis["watch_items"] = watch_items[:6]
    return analysis
