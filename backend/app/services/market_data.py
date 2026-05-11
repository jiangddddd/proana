from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

import httpx

from ..models import Holding
from ..settings import settings


@dataclass
class QuoteSnapshot:
    symbol: str
    current_price: float | None
    prev_close: float | None
    source: str
    open_price: float | None = None
    high_price: float | None = None
    low_price: float | None = None
    volume: int | None = None
    note: str | None = None


def normalize_symbol(symbol: str, market: str) -> str:
    cleaned = symbol.strip().upper()
    digits = "".join(char for char in cleaned if char.isdigit())

    if market == "A股" and digits:
        if digits.startswith(("4", "8")):
            return f"{digits}.BJ"
        if digits.startswith(("5", "6", "9")):
            return f"{digits}.SS"
        return f"{digits}.SZ"
    if market == "港股" and digits:
        return f"{int(digits):04d}.HK"
    return cleaned


def _extract_last_close(result: dict) -> tuple[float | None, float | None]:
    meta = result.get("meta", {})
    indicators = result.get("indicators", {}).get("quote", [{}])
    closes = [value for value in indicators[0].get("close", []) if value is not None]
    current_price = meta.get("regularMarketPrice")
    prev_close = meta.get("previousClose")

    if current_price is None and closes:
        current_price = closes[-1]
    if prev_close is None:
        if len(closes) >= 2:
            prev_close = closes[-2]
        elif closes:
            prev_close = closes[-1]
    return current_price, prev_close


def _extract_last_ohlcv(result: dict) -> tuple[float | None, float | None, float | None, int | None]:
    indicators = result.get("indicators", {}).get("quote", [{}])
    quotes = indicators[0] if indicators else {}
    opens = [value for value in quotes.get("open", []) if value is not None]
    highs = [value for value in quotes.get("high", []) if value is not None]
    lows = [value for value in quotes.get("low", []) if value is not None]
    volumes = [value for value in quotes.get("volume", []) if value is not None]
    open_price = opens[-1] if opens else None
    high_price = highs[-1] if highs else None
    low_price = lows[-1] if lows else None
    volume = int(volumes[-1]) if volumes else None
    return open_price, high_price, low_price, volume


def fetch_realtime_quotes(holdings: Iterable[Holding]) -> dict[str, QuoteSnapshot]:
    """获取实时行情。港股/美股用 yfinance 批量下载，A股/基金跳过（依赖 manual_latest_price）。"""
    quotes: dict[str, QuoteSnapshot] = {}
    if not settings.market_data_enabled:
        return quotes

    # 只处理港股和美股，A股/基金不需要 Yahoo Finance
    target_holdings = [h for h in holdings if h.market in {"港股", "美股"}]
    if not target_holdings:
        return quotes

    import yfinance as yf

    symbols = [normalize_symbol(h.symbol, h.market) for h in target_holdings]
    holding_map = {normalize_symbol(h.symbol, h.market): h for h in target_holdings}

    try:
        data = yf.download(
            symbols,
            period="5d",
            interval="1d",
            auto_adjust=False,
            progress=False,
            threads=False,
        )
        if data.empty:
            return quotes

        for symbol in symbols:
            try:
                if len(symbols) == 1:
                    df = data
                else:
                    df = data[symbol]
                if df.empty:
                    continue
                last = df.iloc[-1]
                prev = df.iloc[-2] if len(df) >= 2 else last
                holding = holding_map[symbol]
                quotes[holding.id] = QuoteSnapshot(
                    symbol=symbol,
                    current_price=round(float(last["Close"]), 4),
                    prev_close=round(float(prev["Close"]), 4),
                    open_price=round(float(last["Open"]), 4) if not last.isna().get("Open", True) else None,
                    high_price=round(float(last["High"]), 4) if not last.isna().get("High", True) else None,
                    low_price=round(float(last["Low"]), 4) if not last.isna().get("Low", True) else None,
                    volume=int(last["Volume"]) if not last.isna().get("Volume", True) else None,
                    source="yfinance",
                )
            except Exception:
                pass
    except Exception:
        pass

    return quotes


def fetch_yfinance_daily_quote(symbol: str, market: str) -> dict[str, Any] | None:
    """从 yfinance 获取单只股票的最近一个已完成交易日行情。仅支持港股、美股。"""
    if market not in {"港股", "美股"}:
        return None

    import yfinance as yf

    normalized = normalize_symbol(symbol, market)
    try:
        ticker = yf.Ticker(normalized)
        df = ticker.history(period="5d", interval="1d", auto_adjust=False)
        if df.empty:
            return None
        last = df.iloc[-1]
        prev = df.iloc[-2] if len(df) >= 2 else last

        return {
            "symbol": symbol,
            "market": market,
            "close": round(float(last["Close"]), 4),
            "prev_close": round(float(prev["Close"]), 4),
            "open": round(float(last["Open"]), 4),
            "high": round(float(last["High"]), 4),
            "low": round(float(last["Low"]), 4),
            "volume": int(last["Volume"]) if not last.isna()["Volume"] else None,
            "trade_date": last.name.date() if hasattr(last.name, "date") else None,
            "source": "yfinance",
        }
    except Exception:
        return None


def fetch_akshare_daily_quote(symbol: str, market: str) -> dict[str, Any] | None:
    """从 AkShare 获取单只股票的最近一个已完成交易日行情。支持 A股、港股、美股。"""
    import akshare as ak
    from datetime import datetime, timedelta

    try:
        from ..models import utcnow
        end = utcnow().strftime("%Y%m%d")
        start = (utcnow() - timedelta(days=10)).strftime("%Y%m%d")

        def _latest_and_prev(df, date_col):
            """无论 df 按什么顺序排列，只取日期最大的一行作为最新，前一行为前收。"""
            import pandas as pd
            df = df.tail(5)  # 只保留最后 5 行，避免全表扫描
            if df.empty:
                return None, None
            if date_col in df.columns:
                df = df.copy()
                df["_dt"] = pd.to_datetime(df[date_col], errors="coerce")
                df = df.sort_values("_dt")
                latest = df.iloc[-1]
                prev = df.iloc[-2] if len(df) >= 2 else latest
                return latest, prev
            # 无法识别日期列时，默认最后一条为最新（保持原有行为）
            return df.iloc[-1], df.iloc[-2] if len(df) >= 2 else df.iloc[-1]

        if market == "A股":
            df = ak.stock_zh_a_hist(symbol=symbol, period="daily", start_date=start, end_date=end, adjust="")
            if df.empty:
                return None
            last, prev = _latest_and_prev(df, "日期")
            if last is None:
                return None
            return {
                "symbol": symbol,
                "market": market,
                "close": round(float(last["收盘"]), 4),
                "prev_close": round(float(prev["收盘"]), 4),
                "open": round(float(last["开盘"]), 4),
                "high": round(float(last["最高"]), 4),
                "low": round(float(last["最低"]), 4),
                "volume": int(last["成交量"]) if not last.isna().get("成交量", True) else None,
                "trade_date": last["日期"] if "日期" in last else None,
                "source": "akshare",
            }

        if market == "港股":
            df = ak.stock_hk_hist(symbol=symbol, period="daily", start_date=start, end_date=end, adjust="")
            if df.empty:
                return None
            last, prev = _latest_and_prev(df, "日期")
            if last is None:
                return None
            return {
                "symbol": symbol,
                "market": market,
                "close": round(float(last["收盘"]), 4),
                "prev_close": round(float(prev["收盘"]), 4),
                "open": round(float(last["开盘"]), 4),
                "high": round(float(last["最高"]), 4),
                "low": round(float(last["最低"]), 4),
                "volume": int(last["成交量"]) if not last.isna().get("成交量", True) else None,
                "trade_date": last["日期"] if "日期" in last else None,
                "source": "akshare",
            }

        if market == "美股":
            df = ak.stock_us_daily(symbol=symbol, adjust="")
            if df.empty:
                return None
            df = df.tail(5)
            last = df.iloc[-1]
            prev = df.iloc[-2] if len(df) >= 2 else last
            return {
                "symbol": symbol,
                "market": market,
                "close": round(float(last["close"]), 4),
                "prev_close": round(float(prev["close"]), 4),
                "open": round(float(last["open"]), 4) if "open" in last else None,
                "high": round(float(last["high"]), 4) if "high" in last else None,
                "low": round(float(last["low"]), 4) if "low" in last else None,
                "volume": int(last["volume"]) if "volume" in last and not last.isna().get("volume", True) else None,
                "trade_date": last["date"].date() if "date" in last and hasattr(last["date"], "date") else None,
                "source": "akshare",
            }

        if market == "基金":
            df = ak.fund_open_fund_info_em(symbol=symbol, indicator="单位净值走势")
            if df.empty:
                return None
            df = df.tail(5)
            last = df.iloc[-1]
            prev = df.iloc[-2] if len(df) >= 2 else last
            nav = round(float(last.iloc[1]), 4)
            prev_nav = round(float(prev.iloc[1]), 4)
            change_pct = round(float(last.iloc[2]), 2) if not last.isna().iloc[2] else None
            return {
                "symbol": symbol,
                "market": market,
                "close": nav,
                "prev_close": prev_nav,
                "open": None,
                "high": None,
                "low": None,
                "volume": None,
                "change_percent": change_pct,
                "trade_date": str(last.iloc[0]),
                "source": "akshare_fund",
            }
    except Exception:
        return None
    return None


def _fetch_crypto_quote_from_coingecko(symbol: str, coingecko_id: str) -> dict[str, Any] | None:
    """CoinGecko fallback：通过 /simple/price 获取实时价格。"""
    from datetime import date
    from ..core.config import settings

    if not settings.coingecko_enabled or not coingecko_id:
        return None

    url = f"{settings.coingecko_base_url}/simple/price"
    headers = {"Content-Type": "application/json"}
    if settings.coingecko_api_key:
        headers["x-cg-demo-api-key"] = settings.coingecko_api_key
    try:
        resp = httpx.get(
            url,
            headers=headers,
            params={
                "ids": coingecko_id,
                "vs_currencies": "usd",
                "include_market_cap": "true",
                "include_24hr_vol": "true",
                "include_24hr_change": "true",
            },
            timeout=settings.coingecko_timeout,
        )
        if resp.status_code != 200:
            return None
        data = resp.json()
        item = data.get(coingecko_id)
        if not item:
            return None
        price = float(item.get("usd", 0))
        if price <= 0:
            return None
        return {
            "symbol": symbol,
            "market": "加密货币",
            "close": round(price, 4),
            "prev_close": round(price / (1 + float(item.get("usd_24h_change", 0) or 0) / 100), 4) if item.get("usd_24h_change") else round(price, 4),
            "open": None,
            "high": None,
            "low": None,
            "volume": round(float(item.get("usd_24h_vol", 0)), 2) if item.get("usd_24h_vol") else None,
            "trade_date": date.today(),
            "source": "coingecko",
            "change_percent": round(float(item.get("usd_24h_change", 0)), 2) if item.get("usd_24h_change") is not None else None,
        }
    except Exception:
        return None


def fetch_crypto_quote(symbol: str, coingecko_id: str | None = None) -> dict[str, Any] | None:
    """获取加密货币实时行情，支持 Binance -> CoinGecko 多级 fallback。symbol 如 BTC、ETH。"""
    from datetime import date
    from ..core.config import settings

    # 1. 主源：Binance
    if settings.binance_enabled:
        binance_symbol = f"{symbol.upper()}USDT"
        url = f"{settings.binance_base_url}/api/v3/ticker/24hr"
        try:
            resp = httpx.get(url, params={"symbol": binance_symbol}, timeout=settings.binance_timeout)
            if resp.status_code == 200:
                data = resp.json()
                return {
                    "symbol": symbol,
                    "market": "加密货币",
                    "close": round(float(data["lastPrice"]), 4),
                    "prev_close": round(float(data["prevClosePrice"]), 4),
                    "open": round(float(data["openPrice"]), 4),
                    "high": round(float(data["highPrice"]), 4),
                    "low": round(float(data["lowPrice"]), 4),
                    "volume": round(float(data["volume"]), 2),
                    "trade_date": date.today(),
                    "source": "binance",
                }
        except Exception:
            pass

    # 2. Fallback：CoinGecko
    if coingecko_id:
        quote = _fetch_crypto_quote_from_coingecko(symbol, coingecko_id)
        if quote:
            return quote

    return None
