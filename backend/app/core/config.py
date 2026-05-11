from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env", override=False)

DEFAULT_LLM_REPORT_SYSTEM_PROMPT = """
你是一名专业、克制的投资账户分析助手。
你只基于给定的组合数据输出日报，不能编造缺失事实。
要求：
1. 先结论后依据。
2. 以组合层分析为主，不要退化为单票点评。
3. 不承诺收益，不给刚性交易指令。
4. 遇到数据不充分时要明确写出不确定性。
5. 输出必须是 JSON，不要加 Markdown 代码块。
""".strip()

DEFAULT_LLM_REPORT_USER_PROMPT_PREFIX = (
    "请根据以下组合数据生成一份中文日报，并严格输出 JSON，字段包括："
    "headline, summary, conclusion, attribution, structure_check, risk_alerts, tomorrow_focus, one_line_suggestion。"
)

DEFAULT_LLM_REPORT_STYLE_CONSTRAINTS = (
    "语言专业克制，不使用梭哈、起飞、稳赚等表达。",
    "先给结论，再给依据。",
    "不要输出明确买卖指令。",
)


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _as_text(value: str | None, default: str) -> str:
    if value is None:
        return default
    normalized = value.replace("\\n", "\n").strip()
    return normalized or default


def _as_text_tuple(value: str | None, default: tuple[str, ...]) -> tuple[str, ...]:
    if value is None:
        return default

    normalized = value.replace("\\n", "\n")
    segments = [item.strip() for item in normalized.split("||")]
    cleaned = tuple(item for item in segments if item)
    return cleaned or default


@dataclass(frozen=True)
class Settings:
    database_backend: str = os.getenv("DATABASE_BACKEND", "sqlite")
    database_url: str = os.getenv("DATABASE_URL", "")
    mysql_host: str = os.getenv("MYSQL_HOST", "127.0.0.1")
    mysql_port: int = int(os.getenv("MYSQL_PORT", "3306"))
    mysql_database: str = os.getenv("MYSQL_DATABASE", "proana")
    mysql_user: str = os.getenv("MYSQL_USER", "root")
    mysql_password: str = os.getenv("MYSQL_PASSWORD", "root")
    mysql_charset: str = os.getenv("MYSQL_CHARSET", "utf8mb4")
    mysql_auto_create_db: bool = _as_bool(os.getenv("MYSQL_AUTO_CREATE_DB"), True)
    sqlite_path: str = os.getenv("SQLITE_PATH", str(BASE_DIR / "data" / "proana.db"))
    auth_session_days: int = int(os.getenv("AUTH_SESSION_DAYS", "30"))
    wechat_miniprogram_appid: str = os.getenv("WECHAT_MINIPROGRAM_APPID", "").strip()
    wechat_miniprogram_secret: str = os.getenv("WECHAT_MINIPROGRAM_SECRET", "").strip()
    wechat_api_base_url: str = os.getenv("WECHAT_API_BASE_URL", "https://api.weixin.qq.com").rstrip("/")
    wechat_api_timeout: float = float(os.getenv("WECHAT_API_TIMEOUT", "8"))
    market_data_enabled: bool = _as_bool(os.getenv("MARKET_DATA_ENABLED"), True)
    market_data_provider: str = os.getenv("MARKET_DATA_PROVIDER", "yahoo")
    market_data_timeout: float = float(os.getenv("MARKET_DATA_TIMEOUT", "8"))
    market_data_user_agent: str = os.getenv(
        "MARKET_DATA_USER_AGENT",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0 Safari/537.36",
    )
    event_data_enabled: bool = _as_bool(os.getenv("EVENT_DATA_ENABLED"), True)
    event_data_provider: str = os.getenv("EVENT_DATA_PROVIDER", "fmp")
    event_data_base_url: str = os.getenv("EVENT_DATA_BASE_URL", "https://financialmodelingprep.com/stable")
    event_data_api_key: str = os.getenv("EVENT_DATA_API_KEY", "")
    event_data_timeout: float = float(os.getenv("EVENT_DATA_TIMEOUT", "8"))
    event_data_lookahead_days: int = int(os.getenv("EVENT_DATA_LOOKAHEAD_DAYS", "7"))
    llm_enabled: bool = _as_bool(os.getenv("LLM_ENABLED"), True)
    llm_base_url: str = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
    llm_api_key: str = os.getenv("LLM_API_KEY", "")
    llm_model: str = os.getenv("LLM_MODEL", "")
    llm_timeout: float = float(os.getenv("LLM_TIMEOUT", "20"))
    llm_report_system_prompt: str = _as_text(
        os.getenv("LLM_REPORT_SYSTEM_PROMPT"),
        DEFAULT_LLM_REPORT_SYSTEM_PROMPT,
    )
    llm_report_user_prompt_prefix: str = _as_text(
        os.getenv("LLM_REPORT_USER_PROMPT_PREFIX"),
        DEFAULT_LLM_REPORT_USER_PROMPT_PREFIX,
    )
    llm_report_style_constraints: tuple[str, ...] = _as_text_tuple(
        os.getenv("LLM_REPORT_STYLE_CONSTRAINTS"),
        DEFAULT_LLM_REPORT_STYLE_CONSTRAINTS,
    )
    tushare_enabled: bool = _as_bool(os.getenv("TUSHARE_ENABLED"), False)
    tushare_token: str = os.getenv("TUSHARE_TOKEN", "")
    tushare_http_url: str = os.getenv("TUSHARE_HTTP_URL", "http://118.89.66.41:8010/").strip()
    tushare_exchange: str = os.getenv("TUSHARE_EXCHANGE", "SSE")
    tushare_sync_batch_size: int = int(os.getenv("TUSHARE_SYNC_BATCH_SIZE", "1000"))
    coingecko_enabled: bool = _as_bool(os.getenv("COINGECKO_ENABLED"), True)
    coingecko_base_url: str = os.getenv("COINGECKO_BASE_URL", "https://api.coingecko.com/api/v3")
    coingecko_api_key: str = os.getenv("COINGECKO_API_KEY", "")
    coingecko_timeout: float = float(os.getenv("COINGECKO_TIMEOUT", "15"))
    coingecko_batch_size: int = int(os.getenv("COINGECKO_BATCH_SIZE", "100"))

    # Binance crypto real-time quotes
    binance_enabled: bool = _as_bool(os.getenv("BINANCE_ENABLED"), True)
    binance_base_url: str = os.getenv("BINANCE_BASE_URL", "https://api.binance.com").rstrip("/")
    binance_timeout: float = float(os.getenv("BINANCE_TIMEOUT", "10"))

    @property
    def resolved_database_url(self) -> str:
        if self.database_url:
            return self.database_url
        if self.database_backend.lower() == "mysql":
            user = quote_plus(self.mysql_user)
            password = quote_plus(self.mysql_password)
            return (
                f"mysql+pymysql://{user}:{password}@{self.mysql_host}:{self.mysql_port}/"
                f"{self.mysql_database}?charset={self.mysql_charset}"
            )
        return f"sqlite:///{Path(self.sqlite_path).resolve()}"


# 基准指数映射（名称 -> 各数据源代码）
BENCHMARK_SYMBOL_MAP: dict[str, dict[str, str]] = {
    # A股
    "沪深300": {"name": "沪深300", "yahoo": "000300.SS", "tushare": "000300.SH", "market": "A股"},
    "中证500": {"name": "中证500", "yahoo": "000905.SS", "tushare": "000905.SH", "market": "A股"},
    "创业板指": {"name": "创业板指", "yahoo": "399006.SZ", "tushare": "399006.SZ", "market": "A股"},
    "上证指数": {"name": "上证指数", "yahoo": "000001.SS", "tushare": "000001.SH", "market": "A股"},
    # 港股
    "恒生指数": {"name": "恒生指数", "yahoo": "^HSI", "tushare": "HSI", "market": "港股"},
    "恒生科技指数": {"name": "恒生科技指数", "yahoo": "^HSTECH", "tushare": "HSTECH", "market": "港股"},
    "恒生中国企业指数": {"name": "恒生中国企业指数", "yahoo": "^HSCE", "tushare": "HSCEI", "market": "港股"},
    # 美股
    "标普500": {"name": "标普500", "yahoo": "^GSPC", "tushare": "SPX", "market": "美股"},
    "纳斯达克100": {"name": "纳斯达克100", "yahoo": "^NDX", "tushare": "NDX", "market": "美股"},
    "道琼斯工业平均指数": {"name": "道琼斯工业平均指数", "yahoo": "^DJI", "tushare": "DJIA", "market": "美股"},
    "罗素2000": {"name": "罗素2000", "yahoo": "^RUT", "tushare": "RUT", "market": "美股"},
}

settings = Settings()
