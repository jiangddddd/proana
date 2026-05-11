from __future__ import annotations

from enum import StrEnum


class MarketScope(StrEnum):
    CN = "A股"
    HK = "港股"
    US = "美股"


class JobStatus(StrEnum):
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"


class AssetType(StrEnum):
    STOCK = "stock"
    ETF = "etf"
    INDEX = "index"
    FUND = "fund"


class RiskEventType(StrEnum):
    RISK_SCORE = "risk_score"
    CONCENTRATION = "concentration"
    INDUSTRY_EXPOSURE = "industry_exposure"
    VOLATILITY = "volatility"
    DRAWDOWN = "drawdown"
    EARNINGS = "earnings"
    MACRO = "macro"
    WATCH = "watch"
