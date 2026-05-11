from __future__ import annotations

import json
import re
from typing import Any

import httpx
from pydantic import BaseModel, ValidationError

from ..models import Portfolio
from ..settings import settings
from .analysis import build_rule_based_report_payload


class LLMReportPayload(BaseModel):
    headline: str
    summary: str
    conclusion: str
    attribution: list[str]
    structure_check: list[str]
    risk_alerts: list[str]
    tomorrow_focus: list[str]
    one_line_suggestion: str


def _json_schema_prompt(payload: dict[str, Any]) -> str:
    return (
        f"{settings.llm_report_user_prompt_prefix}\n\n"
        f"{json.dumps(payload, ensure_ascii=False, indent=2)}"
    )


def _extract_content_text(message_content: Any) -> str:
    if isinstance(message_content, str):
        return message_content
    if isinstance(message_content, list):
        texts: list[str] = []
        for item in message_content:
            if isinstance(item, dict) and item.get("type") == "text":
                text_value = item.get("text")
                if isinstance(text_value, str):
                    texts.append(text_value)
                elif isinstance(text_value, dict) and isinstance(text_value.get("value"), str):
                    texts.append(text_value["value"])
        return "\n".join(texts)
    return ""


def _extract_json_block(content: str) -> str:
    stripped = content.strip()
    if stripped.startswith("{") and stripped.endswith("}"):
        return stripped

    match = re.search(r"\{.*\}", stripped, re.S)
    if not match:
        raise ValueError("LLM response does not contain a JSON object")
    return match.group(0)


def _call_openai_compatible_llm(prompt_payload: dict[str, Any]) -> LLMReportPayload:
    response = httpx.post(
        f"{settings.llm_base_url.rstrip('/')}/chat/completions",
        headers={
            "Authorization": f"Bearer {settings.llm_api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": settings.llm_model,
            "temperature": 0.2,
            "messages": [
                {"role": "system", "content": settings.llm_report_system_prompt},
                {"role": "user", "content": _json_schema_prompt(prompt_payload)},
            ],
        },
        timeout=settings.llm_timeout,
    )
    response.raise_for_status()
    payload = response.json()
    choices = payload.get("choices") or []
    if not choices:
        raise ValueError("LLM response has no choices")
    content = _extract_content_text(choices[0].get("message", {}).get("content"))
    parsed = json.loads(_extract_json_block(content))
    return LLMReportPayload.model_validate(parsed)


def generate_report_payload(portfolio: Portfolio, analysis: dict[str, Any]) -> dict[str, Any]:
    fallback = build_rule_based_report_payload(portfolio, analysis)
    if not settings.llm_enabled or not settings.llm_api_key or not settings.llm_model:
        fallback["data_notes"] = list(fallback.get("data_notes", [])) + [
            "未配置可用的 LLM 服务，当前使用规则模板生成日报。"
        ]
        return fallback

    holdings = analysis["holdings"][:8]
    prompt_payload = {
        "portfolio": {
            "name": portfolio.name,
            "tag": portfolio.tag,
            "benchmark": portfolio.benchmark,
            "risk_preference": portfolio.risk_preference,
        },
        "metrics": analysis["metrics"].model_dump(),
        "holdings": [
            {
                "name": item["name"],
                "symbol": item["symbol"],
                "market": item["market"],
                "industry": item["industry"],
                "position_ratio": item["position_ratio"],
                "daily_change": item["daily_change"],
                "daily_pnl": item["daily_pnl"],
                "total_pnl": item["total_pnl"],
                "quote_source": item["quote_source"],
                "is_core": item["is_core"],
            }
            for item in holdings
        ],
        "contributors": [
            {
                "name": item["name"],
                "symbol": item["symbol"],
                "daily_pnl": item["daily_pnl"],
                "position_ratio": item["position_ratio"],
            }
            for item in analysis["contributors"][:3]
        ],
        "detractors": [
            {
                "name": item["name"],
                "symbol": item["symbol"],
                "daily_pnl": item["daily_pnl"],
                "position_ratio": item["position_ratio"],
            }
            for item in analysis["detractors"][:3]
        ],
        "industry_attribution": [
            {
                "label": item.label,
                "value": item.value,
            }
            for item in analysis.get("industry_attribution_data", [])[:5]
        ],
        "risk_flags": analysis["risk_flags"],
        "dominant_industry": analysis["dominant_industry"],
        "drawdown": analysis["drawdown"],
        "max_drawdown": analysis.get("max_drawdown", 0),
        "capital_flow_effect": analysis.get("capital_flow_effect", 0),
        "external_events": analysis.get("external_events", [])[:5],
        "data_notes": analysis["data_quality_notes"],
        "style_constraints": [
            *settings.llm_report_style_constraints,
        ],
    }

    try:
        llm_payload = _call_openai_compatible_llm(prompt_payload)
        merged = fallback | llm_payload.model_dump()
        merged["generation_mode"] = "llm"
        merged["model_name"] = settings.llm_model
        merged["data_notes"] = list(dict.fromkeys(list(fallback.get("data_notes", []))))
        return merged
    except (httpx.HTTPError, ValidationError, ValueError, json.JSONDecodeError) as exc:
        fallback["data_notes"] = list(fallback.get("data_notes", [])) + [
            f"LLM 生成失败，已回退到规则模板：{exc}"
        ]
        return fallback
