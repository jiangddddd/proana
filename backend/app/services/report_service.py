from __future__ import annotations

from datetime import date

from ..models import Portfolio
from .analysis import build_portfolio_analysis
from .event_data import attach_event_signals
from .reporting import generate_report_payload


class ReportService:
    def build_report(self, portfolio: Portfolio) -> tuple[dict, dict]:
        analysis = build_portfolio_analysis(portfolio)
        analysis = attach_event_signals(portfolio, analysis, date.today())
        payload = generate_report_payload(portfolio, analysis)
        return analysis, payload
