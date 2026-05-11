from __future__ import annotations

import hashlib
from collections import defaultdict
from datetime import date, datetime, time
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import object_session

from ..models import (
    AIReport,
    ASharePublicFund,
    AShareSecurity,
    HKStockSecurity,
    Holding,
    Portfolio,
    PortfolioDailySnapshot,
    SecurityPriceDaily,
    TradeCalendar,
    USStockSecurity,
)
from ..schemas import ChartSlice, HistoryCard, PortfolioMetrics, ReportSectionBlock, RiskModule, SeriesPoint, TrendPoint, WatchItem
from .market_data import QuoteSnapshot

INDUSTRIES = [
    "AI算力",
    "半导体",
    "创新药",
    "红利资产",
    "高端制造",
    "消费",
    "通信",
    "软件服务",
    "新能源",
    "ETF",
]
VOLATILITY_DEFAULT = {
    "AI算力": "high",
    "半导体": "high",
    "创新药": "high",
    "红利资产": "low",
    "高端制造": "medium",
    "消费": "low",
    "通信": "medium",
    "软件服务": "medium",
    "新能源": "high",
    "ETF": "low",
}


def _stable_fraction(seed: str, start: int = 0) -> float:
    digest = hashlib.md5(seed.encode("utf-8")).hexdigest()
    chunk = digest[start : start + 8]
    return int(chunk, 16) / 0xFFFFFFFF


def _pick_industry(symbol: str, market: str) -> str:
    if symbol.startswith(("510", "512", "515", "159")):
        return "ETF"
    idx = int(_stable_fraction(f"industry:{symbol}:{market}") * len(INDUSTRIES))
    return INDUSTRIES[min(idx, len(INDUSTRIES) - 1)]


def _round_money(value: float) -> float:
    return round(value, 2)


def _round_ratio(value: float) -> float:
    return round(value, 4)


def _format_money(value: float) -> str:
    return f"{value:,.2f}"


def _format_pct(value: float) -> str:
    return f"{value * 100:.2f}%"


def _risk_label(score: int) -> str:
    if score >= 75:
        return "偏高"
    if score >= 50:
        return "中等"
    if score > 0:
        return "健康"
    return "待分析"


def _risk_tone(score: int, daily_pnl: float) -> str:
    if score >= 80:
        return "中性偏谨慎"
    if score >= 65:
        return "偏谨慎"
    if daily_pnl > 0:
        return "偏积极"
    if daily_pnl < 0:
        return "观察"
    return "中性"


def _short_label(date_value: str) -> str:
    if len(date_value) >= 10:
        return date_value[5:]
    return date_value


def _simulate_market_data(holding: Holding) -> QuoteSnapshot:
    price_seed = f"price:{holding.symbol}:{holding.market}:{holding.cost_price}"
    daily_seed = f"day:{holding.symbol}:{holding.market}"

    simulated_latest = max(0.01, holding.cost_price * (0.88 + _stable_fraction(price_seed) * 0.28))
    simulated_daily_change = -0.035 + _stable_fraction(daily_seed) * 0.07
    current_price = holding.manual_latest_price if holding.manual_latest_price is not None else simulated_latest
    prev_close = holding.manual_prev_close if holding.manual_prev_close is not None else current_price / (1 + simulated_daily_change)

    return QuoteSnapshot(
        symbol=holding.symbol,
        current_price=round(float(max(current_price, 0.01)), 4),
        prev_close=round(float(max(prev_close, 0.01)), 4),
        source="manual" if holding.manual_latest_price is not None and holding.manual_prev_close is not None else "simulated",
        open_price=round(float(max(prev_close, 0.01)), 4),
        high_price=round(float(max(current_price, prev_close, 0.01)), 4),
        low_price=round(float(min(max(current_price, 0.01), max(prev_close, 0.01))), 4),
        volume=None,
        note=None,
    )


def _resolve_quote_for_holding(holding: Holding, realtime_quotes: dict[str, QuoteSnapshot]) -> tuple[QuoteSnapshot, str | None]:
    quote = realtime_quotes.get(holding.id)
    if quote and quote.current_price is not None and quote.prev_close is not None:
        return quote, None

    if holding.manual_latest_price is not None and holding.manual_prev_close is not None:
        return (
            QuoteSnapshot(
                symbol=holding.symbol,
                current_price=holding.manual_latest_price,
                prev_close=holding.manual_prev_close,
                source="manual",
                note=quote.note if quote else None,
            ),
            quote.note if quote else None,
        )

    fallback = _simulate_market_data(holding)
    return fallback, quote.note if quote else "未配置实时价格，已使用模拟行情快照。"


def _dedupe_notes(notes: list[str]) -> list[str]:
    seen: set[str] = set()
    output: list[str] = []
    for note in notes:
        if note and note not in seen:
            seen.add(note)
            output.append(note)
    return output


def _get_ts_code(db, symbol: str, market: str) -> str | None:
    if market == "A股":
        row = db.scalar(select(AShareSecurity).where(AShareSecurity.symbol == symbol))
        return row.ts_code if row else None
    if market == "港股":
        row = db.scalar(select(HKStockSecurity).where(HKStockSecurity.symbol == symbol))
        return row.ts_code if row else None
    if market == "美股":
        row = db.scalar(select(USStockSecurity).where(USStockSecurity.symbol == symbol))
        return row.ts_code if row else None
    if market == "基金":
        row = db.scalar(select(ASharePublicFund).where(ASharePublicFund.symbol == symbol))
        return row.ts_code if row else None
    if market == "加密货币":
        return None
    return symbol


def _resolve_effective_trade_date(db, market: str, symbol: str) -> date:
    from ..models import utcnow
    now = utcnow()
    today = now.date()

    # 加密货币 24/7 交易，不需要交易日判断
    if market == "加密货币":
        return today

    exchange_map = {"A股": "SSE", "港股": "HK", "美股": "US", "基金": "SSE"}
    exchange = exchange_map.get(market, "SSE")

    cal = db.scalar(
        select(TradeCalendar).where(
            TradeCalendar.exchange == exchange,
            TradeCalendar.cal_date == today,
        )
    )

    if not cal or not cal.is_open:
        return cal.pretrade_date if cal else today

    # 美股：用美东时间判断。美股开盘美东 09:30，收盘 16:00。
    # 北京时间 = UTC+8，美东夏令时 = UTC-4，差 12h。
    # 北京时间 17:10 → 美东 05:10，美股当天还没开盘，应返回 pretrade_date。
    if market == "美股":
        from datetime import timezone, timedelta
        et_offset = timedelta(hours=-4) if _is_us_dst(today) else timedelta(hours=-5)
        et_now = now.replace(tzinfo=timezone(timedelta(hours=8))).astimezone(timezone(et_offset))
        if et_now.hour < 16:
            return cal.pretrade_date
        return today

    # 收盘缓冲时间（数据通常需要一点延迟才能同步到本地）
    market_close_times = {
        "A股": time(15, 30),
        "基金": time(15, 30),
        "港股": time(16, 30),
    }
    close_time = market_close_times.get(market, time(15, 30))
    if now.time() < close_time:
        return cal.pretrade_date

    # A股/基金再确认 daily 表数据是否已落地
    if market in ("A股", "基金"):
        ts_code = _get_ts_code(db, symbol, market)
        if ts_code:
            daily = db.scalar(
                select(SecurityPriceDaily).where(
                    SecurityPriceDaily.ts_code == ts_code,
                    SecurityPriceDaily.trade_date == today,
                )
            )
            if not daily or daily.close_price is None:
                return cal.pretrade_date

    return today


def _is_us_dst(d: date) -> bool:
    """粗略判断给定日期是否在美国夏令时期间（3月第2个周日~11月第1个周日）。"""
    import calendar
    if d.month < 3 or d.month > 11:
        return False
    if 4 <= d.month <= 10:
        return True
    # 3月：第2个周日之后
    if d.month == 3:
        first_sunday = 8 - calendar.monthrange(d.year, 3)[0]
        if first_sunday < 1:
            first_sunday += 7
        second_sunday = first_sunday + 7
        return d.day >= second_sunday
    # 11月：第1个周日之前
    if d.month == 11:
        first_sunday = 8 - calendar.monthrange(d.year, 11)[0]
        if first_sunday < 1:
            first_sunday += 7
        return d.day < first_sunday
    return False


def _build_previous_snapshot_map(portfolio: Portfolio, as_of: date) -> dict[str, Any]:
    latest_by_holding: dict[str, Any] = {}
    for snapshot in sorted(portfolio.holding_snapshots, key=lambda item: item.trade_date):
        if snapshot.trade_date >= as_of:
            continue
        latest_by_holding[snapshot.holding_id] = snapshot
    return latest_by_holding


def _resolve_prev_close(
    quote: QuoteSnapshot,
    previous_snapshot: Any | None,
    current_price: float,
) -> tuple[float, str]:
    if quote.source in {"yahoo_finance", "manual"} and quote.prev_close:
        return _round_money(float(quote.prev_close)), "live_quote"
    if previous_snapshot and previous_snapshot.close_price:
        return _round_money(float(previous_snapshot.close_price)), "holding_snapshot"
    if quote.prev_close:
        return _round_money(float(quote.prev_close)), quote.source
    return _round_money(current_price or 0.01), quote.source


def _build_effective_quantity(current_quantity: float, previous_snapshot: Any | None) -> tuple[float, float]:
    if not previous_snapshot:
        return current_quantity, 0.0

    previous_quantity = max(float(previous_snapshot.quantity or 0), 0.0)
    effective_quantity = min(current_quantity, previous_quantity) if previous_quantity else current_quantity
    flow_quantity = current_quantity - previous_quantity
    return effective_quantity, flow_quantity


def _build_drawdown_data(performance_curve: list[TrendPoint]) -> tuple[list[SeriesPoint], float, float]:
    if not performance_curve:
        return [], 0.0, 0.0

    peak = 0.0
    worst_drawdown = 0.0
    drawdown_points: list[SeriesPoint] = []
    for point in performance_curve:
        peak = max(peak, point.value)
        drawdown = ((point.value - peak) / peak) if peak else 0.0
        worst_drawdown = min(worst_drawdown, drawdown)
        drawdown_points.append(SeriesPoint(label=_short_label(point.date), value=round(drawdown * 100, 2)))
    return drawdown_points, drawdown_points[-1].value, round(worst_drawdown * 100, 2)


def _build_weekly_return(performance_curve: list[TrendPoint]) -> float:
    if len(performance_curve) < 2:
        return 0.0
    base_index = max(0, len(performance_curve) - 6)
    base_value = performance_curve[base_index].value
    current_value = performance_curve[-1].value
    if not base_value:
        return 0.0
    return _round_ratio((current_value - base_value) / base_value)


def _build_one_line(metrics: PortfolioMetrics, daily_pnl: float, top3_ratio: float) -> str:
    if metrics.holdings_count == 0:
        return "这个组合还没有足够数据，先补齐持仓再谈结论。"
    if daily_pnl > 0 and metrics.risk_score >= 75:
        return "今天的修复更像核心仓位在回暖，不是全面走强，先看结构风险有没有真正下降。"
    if daily_pnl > 0:
        return "账户今天在修复，但真正值得盯的是优势仓位能否延续，而不是单日数字本身。"
    if daily_pnl < 0 and metrics.risk_score >= 75:
        return "当前要处理的不是情绪本身，而是高集中和高波动会不会把回撤继续放大。"
    if daily_pnl < 0:
        return "这更像一次需要确认的回撤，先看头部仓位和主题暴露是否继续恶化。"
    if top3_ratio >= 0.6:
        return "账户进入等待确认阶段，重点不是频繁操作，而是确认头部仓位的方向是否继续有效。"
    return "组合暂时平稳，接下来更值得观察风险是否重新向少数仓位聚集。"


def _build_watch_items(
    portfolio: Portfolio,
    holdings_sorted: list[dict[str, Any]],
    dominant_industry: str,
    max_industry_ratio: float,
    metrics: PortfolioMetrics,
    current_drawdown: float,
) -> list[WatchItem]:
    if not holdings_sorted:
        return []

    focus_tags = portfolio.focus_tags or ["集中度", "回撤", "财报", "宏观数据"]
    lead = holdings_sorted[0]
    watch_items = [
        WatchItem(
            title=f"{lead['name']} 的持续性",
            desc=f"它当前是第一大仓位，占比 {_format_pct(lead['position_ratio'])}，下一步最该确认的是走势延续，而不是情绪追涨。",
            type="核心仓位",
        ),
        WatchItem(
            title=f"{dominant_industry} 暴露仍偏高",
            desc=f"当前该方向约占组合 {_format_pct(max_industry_ratio)}，更适合看主题是否扩散，而不是只看单票表现。",
            type="结构风险",
        ),
    ]

    if metrics.risk_score >= 75:
        watch_items.append(
            WatchItem(
                title="先处理结构，再决定是否继续进攻",
                desc=f"当前风险评分 {metrics.risk_score} 分，说明组合的集中度和高波动敞口已经需要优先处理。",
                type="动作建议",
            )
        )
    elif current_drawdown <= -4:
        watch_items.append(
            WatchItem(
                title="回撤修复是否成立",
                desc=f"当前阶段回撤 {current_drawdown:.2f}%，如果后续修复不连续，组合舒适度会继续下降。",
                type="回撤观察",
            )
        )
    else:
        watch_items.append(
            WatchItem(
                title=f"把 {focus_tags[0]} 纳入日报重点",
                desc="让你的常看风险项和每日结论对齐，长期比只盯涨跌更有价值。",
                type="偏好提醒",
            )
        )
    return watch_items


def _build_risk_modules(
    top1_ratio: float,
    top3_ratio: float,
    max_industry_ratio: float,
    dominant_industry: str,
    high_volatility_ratio: float,
    current_drawdown: float,
    watch_items_count: int,
) -> list[RiskModule]:
    concentration_score = min(100, round(top3_ratio * 130))
    theme_score = min(100, round(max_industry_ratio * 160))
    drawdown_score = min(100, round(abs(current_drawdown) * 10 + high_volatility_ratio * 25))
    event_score = min(100, round(high_volatility_ratio * 115 + watch_items_count * 4))

    return [
        RiskModule(
            title="集中度风险",
            score=concentration_score,
            desc=f"前 1 大持仓占比 {_format_pct(top1_ratio)}，前 3 大持仓占比 {_format_pct(top3_ratio)}。当头部仓位方向判断出错时，账户波动会被放大。",
            action="考虑补充缓冲仓位，或者降低对单一核心仓位的依赖。",
        ),
        RiskModule(
            title="主题暴露风险",
            score=theme_score,
            desc=f"{dominant_industry} 当前约占组合 {_format_pct(max_industry_ratio)}，如果主题热度切换，净值会同步承压。",
            action="把主题仓位拆成主线和观察仓，避免所有收益都押在一个方向上。",
        ),
        RiskModule(
            title="回撤承受力",
            score=drawdown_score,
            desc=f"当前阶段回撤 {current_drawdown:.2f}%，这反映的是账户的持有舒适度，而不只是单日涨跌。",
            action="先确认回撤是否止稳，再决定是否扩大风险暴露。",
        ),
        RiskModule(
            title="事件敏感度",
            score=event_score,
            desc=f"高波动仓位占比 {_format_pct(high_volatility_ratio)}，说明账户更容易被事件和情绪驱动放大波动。",
            action="把接下来 1-2 个交易日真正影响头部仓位的事件单独列出来跟踪。",
        ),
    ]


def _build_report_sections(
    latest_report: AIReport | None,
    headline: str,
    summary: str,
    attribution_text: list[str],
    structure_text: list[str],
    risk_flags: list[str],
) -> list[ReportSectionBlock]:
    if latest_report:
        return [
            ReportSectionBlock(title="今日结论", content=latest_report.conclusion),
            ReportSectionBlock(title="收益归因", content=" ".join(latest_report.attribution)),
            ReportSectionBlock(title="结构体检", content=" ".join(latest_report.structure_check)),
            ReportSectionBlock(title="风险提醒", content=" ".join(latest_report.risk_alerts)),
        ]

    return [
        ReportSectionBlock(title="今日结论", content=f"{headline} {summary}"),
        ReportSectionBlock(title="收益归因", content=" ".join(attribution_text)),
        ReportSectionBlock(title="结构体检", content=" ".join(structure_text)),
        ReportSectionBlock(title="风险提醒", content=" ".join(risk_flags)),
    ]


def build_portfolio_analysis(portfolio: Portfolio) -> dict[str, Any]:
    holdings_data: list[dict[str, Any]] = []
    data_quality_notes: list[str] = []
    as_of = date.today()
    capital_flow_effect = 0.0

    for holding in portfolio.holdings:
        industry = holding.industry or _pick_industry(holding.symbol, holding.market)
        volatility_level = holding.volatility_level or VOLATILITY_DEFAULT.get(industry, "medium")

        quantity = max(holding.quantity, 0)
        current_price = _round_money(float(holding.manual_latest_price or holding.cost_price))
        prev_close = _round_money(float(holding.manual_prev_close or current_price))
        market_value = quantity * current_price
        total_cost = quantity * holding.cost_price
        daily_pnl = (current_price - prev_close) * quantity
        total_pnl = market_value - total_cost
        daily_change = (current_price - prev_close) / prev_close if prev_close else 0

        holdings_data.append(
            {
                "id": holding.id,
                "portfolio_id": holding.portfolio_id,
                "symbol": holding.symbol,
                "name": holding.name,
                "market": holding.market,
                "quantity": quantity,
                "cost_price": _round_money(holding.cost_price),
                "current_price": current_price,
                "prev_close": prev_close,
                "quote_source": "holding",
                "market_value": _round_money(market_value),
                "daily_pnl": _round_money(daily_pnl),
                "total_pnl": _round_money(total_pnl),
                "total_return": _round_ratio(total_pnl / total_cost) if total_cost else 0,
                "position_ratio": 0.0,
                "daily_change": _round_ratio(daily_change),
                "buy_date": holding.buy_date,
                "tag": holding.tag,
                "note": holding.note,
                "industry": industry,
                "volatility_level": volatility_level,
                "is_core": holding.is_core,
                "trade_date": holding.trade_date,
            }
        )

    total_market_value = sum(item["market_value"] for item in holdings_data)
    total_cost = sum(item["cost_price"] * item["quantity"] for item in holdings_data)
    previous_value = sum(item["prev_close"] * item["quantity"] for item in holdings_data)
    daily_pnl = sum(item["daily_pnl"] for item in holdings_data)
    total_pnl = total_market_value - total_cost
    total_return = total_pnl / total_cost if total_cost else 0
    daily_return = daily_pnl / previous_value if previous_value else 0

    if not holdings_data:
        data_quality_notes.append("当前组合尚未录入持仓，不足以下结论。")

    data_quality_notes = _dedupe_notes(data_quality_notes)

    for item in holdings_data:
        item["position_ratio"] = _round_ratio(item["market_value"] / total_market_value) if total_market_value else 0

    holdings_sorted = sorted(holdings_data, key=lambda item: item["market_value"], reverse=True)

    industry_value_map: defaultdict[str, float] = defaultdict(float)
    high_volatility_value = 0.0
    core_swing_names: list[str] = []
    for item in holdings_sorted:
        industry_value_map[item["industry"] or "未分类"] += item["market_value"]
        if item["volatility_level"] == "high":
            high_volatility_value += item["market_value"]
        if item["is_core"] and abs(item["daily_change"]) >= 0.05:
            core_swing_names.append(item["name"])

    top1_ratio = holdings_sorted[0]["position_ratio"] if holdings_sorted else 0
    top3_ratio = sum(item["position_ratio"] for item in holdings_sorted[:3]) if holdings_sorted else 0
    max_industry_ratio = max(industry_value_map.values(), default=0) / total_market_value if total_market_value else 0
    high_volatility_ratio = high_volatility_value / total_market_value if total_market_value else 0

    snapshots = sorted(portfolio.snapshots, key=lambda item: item.snapshot_date)
    performance_curve = [
        TrendPoint(
            date=snapshot.snapshot_date.isoformat(),
            value=snapshot.total_market_value,
            risk_score=snapshot.risk_score,
            return_pct=round((snapshot.total_return or 0) * 100, 2),
            benchmark_return_pct=round((snapshot.benchmark_return_pct or 0), 2),
        )
        for snapshot in snapshots[-29:]
    ]
    if holdings_sorted:
        today = as_of.isoformat()
        if not performance_curve or performance_curve[-1].date != today:
            total_return_pct = ((total_market_value - total_cost) / total_cost * 100) if total_cost else 0.0
            performance_curve.append(TrendPoint(
                date=today,
                value=_round_money(total_market_value),
                risk_score=None,
                return_pct=round(total_return_pct, 2),
                benchmark_return_pct=0.0,
            ))

    performance_data = [
        SeriesPoint(label=_short_label(point.date), value=point.value)
        for point in performance_curve[-7:]
    ]
    drawdown_data, current_drawdown, max_drawdown = _build_drawdown_data(performance_curve)
    weekly_return = _build_weekly_return(performance_curve)

    risk_score = 0 if not holdings_sorted else 18
    risk_flags: list[str] = []
    if top1_ratio >= 0.35:
        risk_score += 18
        risk_flags.append(f"第一大持仓占比 {_format_pct(top1_ratio)}，头部仓位会显著放大账户波动。")
    if top3_ratio >= 0.65:
        risk_score += 16
        risk_flags.append(f"前三大持仓合计占比 {_format_pct(top3_ratio)}，组合集中度偏高。")
    if max_industry_ratio >= 0.45:
        dominant_industry = max(industry_value_map.items(), key=lambda item: item[1])[0]
        risk_score += 14
        risk_flags.append(f"{dominant_industry} 暴露约 {_format_pct(max_industry_ratio)}，行业回撤容易同步传导到账户。")
    if high_volatility_ratio >= 0.35:
        risk_score += 12
        risk_flags.append(f"高波动仓位占比 {_format_pct(high_volatility_ratio)}，说明组合对事件和情绪更敏感。")
    if daily_return <= -0.02:
        risk_score += 10
        risk_flags.append(f"组合当日回撤 {_format_pct(daily_return)}，说明短线情绪压力已明显传导到账户。")
    if weekly_return <= -0.04:
        risk_score += 8
        risk_flags.append(f"本周组合累计回撤 {_format_pct(weekly_return)}，说明短期趋势仍在承压。")
    if current_drawdown <= -5:
        risk_score += 10
        risk_flags.append(f"当前阶段回撤约 {current_drawdown:.2f}%，账户舒适度明显下降。")
    if len(holdings_sorted) <= 2 and holdings_sorted:
        risk_score += 8
        risk_flags.append("当前持仓数量较少，分散度不足。")
    if core_swing_names:
        risk_score += 8
        risk_flags.append(f"核心持仓 {', '.join(core_swing_names[:2])} 波动放大，建议优先确认后续延续性。")

    risk_score = min(96, risk_score)
    if holdings_sorted and not risk_flags:
        risk_flags.append("当前组合结构相对均衡，暂未出现需要优先处理的风险项。")
    if performance_curve:
        performance_curve[-1].risk_score = risk_score

    position_distribution = [
        ChartSlice(label=item["name"], value=item["market_value"], ratio=item["position_ratio"])
        for item in holdings_sorted[:6]
    ]
    industry_distribution = [
        ChartSlice(
            label=industry,
            value=_round_money(value),
            ratio=_round_ratio(value / total_market_value) if total_market_value else 0,
        )
        for industry, value in sorted(industry_value_map.items(), key=lambda item: item[1], reverse=True)
    ]
    industry_data = [
        SeriesPoint(label=item.label, value=round(item.ratio * 100, 2))
        for item in industry_distribution
    ]

    contributors = sorted(holdings_sorted, key=lambda item: item["daily_pnl"], reverse=True)
    detractors = sorted(holdings_sorted, key=lambda item: item["daily_pnl"])
    dominant_industry = industry_distribution[0].label if industry_distribution else "暂无"
    industry_contribution_map: defaultdict[str, float] = defaultdict(float)
    for item in holdings_sorted:
        industry_contribution_map[item["industry"] or "未分类"] += item["daily_pnl"]
    attribution_data = [
        SeriesPoint(label=item["symbol"], value=item["daily_pnl"])
        for item in sorted(holdings_sorted, key=lambda row: abs(row["daily_pnl"]), reverse=True)[:6]
    ]
    industry_attribution_data = [
        SeriesPoint(label=industry, value=_round_money(value))
        for industry, value in sorted(industry_contribution_map.items(), key=lambda row: abs(row[1]), reverse=True)[:6]
    ]

    metrics = PortfolioMetrics(
        total_market_value=_round_money(total_market_value),
        total_cost=_round_money(total_cost),
        daily_pnl=_round_money(daily_pnl),
        total_pnl=_round_money(total_pnl),
        total_return=_round_ratio(total_return),
        daily_return=_round_ratio(daily_return),
        weekly_return=_round_ratio(weekly_return),
        max_drawdown=_round_ratio(max_drawdown / 100),
        holdings_count=len(holdings_sorted),
        risk_score=risk_score,
        risk_label=_risk_label(risk_score),
        top1_ratio=_round_ratio(top1_ratio),
        top3_ratio=_round_ratio(top3_ratio),
        max_industry_ratio=_round_ratio(max_industry_ratio),
        high_volatility_ratio=_round_ratio(high_volatility_ratio),
        data_quality_notes=data_quality_notes,
    )

    if not holdings_sorted:
        headline = "这个组合还没有足够数据"
        summary = "先录入至少一条持仓，再开始生成日报、风险体检和历史回看。"
    elif daily_pnl > 0 and risk_score >= 75:
        headline = "修复不错，但高风险结构还在"
        summary = f"账户今日回升 {_format_money(daily_pnl)}，主要来自头部仓位修复，但当前风险评分已到 {risk_score} 分。"
    elif daily_pnl > 0:
        headline = f"账户延续修复，{contributors[0]['name']} 贡献最多"
        summary = f"组合今日浮盈 {_format_money(daily_pnl)}，结构仍在可跟踪范围内，当前风险评分 {risk_score} 分。"
    elif daily_pnl < 0 and risk_score >= 75:
        headline = f"账户回撤放大，{detractors[0]['name']} 拖累明显"
        summary = f"组合今日回撤 {_format_money(abs(daily_pnl))}，问题不只在价格本身，也在结构风险已抬升到 {risk_score} 分。"
    elif daily_pnl < 0:
        headline = f"账户短线承压，{detractors[0]['name']} 是主要拖累"
        summary = f"组合今日浮亏 {_format_money(abs(daily_pnl))}，但目前更值得确认的是回撤是否会继续扩散。"
    else:
        headline = "账户暂时平稳，等待新的确认信号"
        summary = f"组合日内变化不大，当前风险评分 {risk_score} 分，更该关注结构是否重新向少数仓位集中。"

    one_line = _build_one_line(metrics, daily_pnl, top3_ratio)
    watch_items = _build_watch_items(portfolio, holdings_sorted, dominant_industry, max_industry_ratio, metrics, current_drawdown)
    risk_modules = _build_risk_modules(
        top1_ratio=top1_ratio,
        top3_ratio=top3_ratio,
        max_industry_ratio=max_industry_ratio,
        dominant_industry=dominant_industry,
        high_volatility_ratio=high_volatility_ratio,
        current_drawdown=current_drawdown,
        watch_items_count=len(watch_items),
    )

    attribution_text = [
        f"正向贡献更集中在 {contributors[0]['name']}，这说明净值变化仍然主要由头部仓位驱动。"
        if contributors
        else "暂无足够持仓，不足以判断收益归因。",
        f"当前最大的拖累来自 {detractors[0]['name']}，需要结合仓位权重判断它对账户的真实影响。"
        if detractors
        else "暂无足够持仓，不足以判断拖累来源。",
        f"行业层面以 {dominant_industry} 为最大暴露方向，且行业日度归因最明显的方向是 {industry_attribution_data[0].label if industry_attribution_data else dominant_industry}。",
    ]
    structure_text = [
        f"第一大持仓占比 {_format_pct(top1_ratio)}，前三大持仓占比 {_format_pct(top3_ratio)}。",
        f"最大行业暴露约 {_format_pct(max_industry_ratio)}，高波动仓位占比 {_format_pct(high_volatility_ratio)}。",
        f"当前阶段回撤约 {current_drawdown:.2f}%，历史最大回撤约 {max_drawdown:.2f}%，本周累计涨跌 {_format_pct(weekly_return)}。",
    ]

    latest_report = max(portfolio.reports, key=lambda item: item.report_date, default=None)
    report_sections = _build_report_sections(
        latest_report=latest_report,
        headline=headline,
        summary=summary,
        attribution_text=attribution_text,
        structure_text=structure_text,
        risk_flags=risk_flags,
    )
    history_cards = [
        HistoryCard(
            report_id=item.id,
            date=item.report_date.isoformat(),
            tone=_risk_tone(int(item.metrics.get("risk_score", 0)), float(item.metrics.get("daily_pnl", 0))),
            score=int(item.metrics.get("risk_score", 0)),
            title=item.headline,
            text=item.summary,
        )
        for item in sorted(portfolio.reports, key=lambda item: item.report_date, reverse=True)
    ]

    return {
        "metrics": metrics,
        "holdings": holdings_sorted,
        "position_distribution": position_distribution,
        "industry_distribution": industry_distribution,
        "performance_curve": performance_curve,
        "performance_data": performance_data,
        "industry_data": industry_data,
        "industry_attribution_data": industry_attribution_data,
        "drawdown_data": drawdown_data,
        "drawdown": current_drawdown,
        "max_drawdown": max_drawdown,
        "attribution_data": attribution_data,
        "headline": headline,
        "summary": summary,
        "one_line": one_line,
        "watch_items": watch_items,
        "contributors": contributors,
        "detractors": detractors,
        "risk_flags": risk_flags,
        "risk_modules": risk_modules,
        "dominant_industry": dominant_industry,
        "industry_rankings": industry_distribution,
        "report_sections": report_sections,
        "history_cards": history_cards,
        "capital_flow_effect": _round_money(capital_flow_effect),
        "external_events": [],
        "data_quality_notes": data_quality_notes,
    }


def build_rule_based_report_payload(portfolio: Portfolio, analysis: dict[str, Any]) -> dict[str, Any]:
    metrics: PortfolioMetrics = analysis["metrics"]
    contributors = analysis["contributors"]
    detractors = analysis["detractors"]
    risk_flags = analysis["risk_flags"]
    data_notes = list(analysis["data_quality_notes"])
    external_events = analysis.get("external_events", [])
    capital_flow_effect = float(analysis.get("capital_flow_effect", 0) or 0)

    if metrics.holdings_count == 0:
        return {
            "headline": "暂无持仓，暂时无法生成完整日报",
            "summary": "当前组合为空，系统已提示先完成持仓录入。",
            "conclusion": "当前组合尚未录入任何持仓，因此系统无法判断收益来源、结构风险与明日关注点。建议先补齐至少一条持仓，再生成日报。",
            "attribution": ["暂无持仓数据，不足以下结论。"],
            "structure_check": ["组合为空，无法判断集中度、行业暴露与高波动敞口。"],
            "risk_alerts": ["暂无持仓数据，当前无法生成有效风险提醒。"],
            "tomorrow_focus": ["先补录持仓与价格信息，完成首篇日报。"],
            "one_line_suggestion": "先把组合录完整，再谈分析。",
            "data_notes": data_notes,
            "metrics": metrics.model_dump(),
            "generation_mode": "template",
            "model_name": None,
        }

    lead_gainer = contributors[0]
    lead_loser = detractors[0]
    largest_holding = analysis["holdings"][0] if analysis["holdings"] else None
    direction_text = "走强" if metrics.daily_pnl > 0 else "承压" if metrics.daily_pnl < 0 else "持平"
    conclusion = (
        f"今日组合整体{direction_text}，账户日度变动为 {_format_money(metrics.daily_pnl)}，"
        f"总资产约 {_format_money(metrics.total_market_value)}。"
        f"主要原因来自 {lead_gainer['name']} 与 {lead_loser['name']} 的分化表现，"
        f"当前风险评分为 {metrics.risk_score} 分，处于“{metrics.risk_label}”区间。"
        f"本周累计表现 {_format_pct(metrics.weekly_return)}，阶段最大回撤约 {_format_pct(metrics.max_drawdown)}。"
    )

    attribution = [
        f"正向贡献主要来自 {lead_gainer['name']}，单日贡献 {_format_money(lead_gainer['daily_pnl'])}，占组合仓位 {_format_pct(lead_gainer['position_ratio'])}。",
        f"主要拖累来自 {lead_loser['name']}，单日拖累 {_format_money(abs(lead_loser['daily_pnl']))}，需结合仓位权重继续观察。",
        f"行业层面以 {analysis['dominant_industry']} 为最大暴露方向，当前更应从组合结构而非单票情绪理解净值波动。",
    ]
    if abs(capital_flow_effect) >= 1:
        attribution.append(f"组合较上一份快照还存在约 {_format_money(abs(capital_flow_effect))} 的资金流变动，日度归因已尽量剔除加减仓的扰动。")

    structure_check = [
        f"第一大持仓占比 {_format_pct(metrics.top1_ratio)}，前三大持仓占比 {_format_pct(metrics.top3_ratio)}。",
        f"最大行业暴露约 {_format_pct(metrics.max_industry_ratio)}，高波动仓位占比 {_format_pct(metrics.high_volatility_ratio)}。",
        f"当前阶段回撤约 {_format_pct(metrics.max_drawdown)}，说明组合历史波动承受度仍需持续跟踪。",
    ]

    tomorrow_focus = [
        f"优先盯住第一大仓位 {largest_holding['name']} 的延续表现，仓位变化最能影响次日账户波动。"
        if largest_holding
        else "优先关注头部仓位的连续性表现。",
        f"继续跟踪 {analysis['dominant_industry']} 板块情绪，若板块回撤扩散，组合净值会同步放大。",
        "若准备做调仓，建议先确认结构风险是否下降，再判断是否需要继续提高进攻仓。",
    ]
    for event in external_events[:2]:
        tomorrow_focus.append(f"{event['title']}：{event['content']}")

    one_line_suggestion = (
        "先处理结构风险，再决定是否继续进攻。"
        if metrics.risk_score >= 65
        else "继续跟踪核心仓位持续性，不必为了小波动频繁重构组合。"
    )

    return {
        "headline": analysis["headline"],
        "summary": analysis["summary"],
        "conclusion": conclusion,
        "attribution": attribution,
        "structure_check": structure_check,
        "risk_alerts": risk_flags,
        "tomorrow_focus": tomorrow_focus,
        "one_line_suggestion": one_line_suggestion,
        "data_notes": data_notes,
        "metrics": metrics.model_dump(),
        "generation_mode": "template",
        "model_name": None,
    }


def build_report_list_item(report: AIReport) -> dict[str, Any]:
    score = int(report.metrics.get("risk_score", 0))
    daily_pnl = float(report.metrics.get("daily_pnl", 0))
    return {
        "id": report.id,
        "portfolio_id": report.portfolio_id,
        "report_date": report.report_date,
        "headline": report.headline,
        "summary": report.summary,
        "risk_score": score,
        "tone": _risk_tone(score, daily_pnl),
        "text": report.summary,
        "generation_mode": report.generation_mode,
        "model_name": report.model_name,
        "created_at": report.created_at,
    }


def build_snapshot_point(snapshot: PortfolioDailySnapshot) -> TrendPoint:
    return TrendPoint(
        date=snapshot.snapshot_date.isoformat(),
        value=snapshot.total_market_value,
        risk_score=snapshot.risk_score,
    )
