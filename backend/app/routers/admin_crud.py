from __future__ import annotations

import json
from datetime import date, datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import Integer, String, asc, cast, desc, inspect, or_
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import (
    AIReport,
    ASharePublicFund,
    AShareSecurity,
    AuthSession,
    Base,
    BenchmarkInfo,
    BenchmarkQuote,
    HKStockSecurity,
    Holding,
    HoldingDailySnapshot,
    Notification,
    Portfolio,
    PortfolioDailySnapshot,
    PortfolioProfile,
    PriceSnapshot,
    RiskEvent,
    ScheduledJob,
    Security,
    SecurityIndustryMap,
    SecurityPriceDaily,
    SyncJobLog,
    TradeCalendar,
    USStockSecurity,
    User,
    UserPreference,
)
from ..security import get_current_user

router = APIRouter(prefix="/api/admin", tags=["admin"])

TABLE_GROUPS: dict[str, dict[str, str]] = {
    "user": {"label": "用户与权限", "description": "账号、会话和偏好配置相关数据。"},
    "portfolio": {"label": "组合与持仓", "description": "组合、持仓和提醒等业务主数据。"},
    "market": {"label": "市场主数据", "description": "证券主表、交易日历和行情基础表。"},
    "snapshot": {"label": "快照与日志", "description": "历史快照、风险事件和同步日志。"},
    "scheduler": {"label": "任务与调度", "description": "调度任务和后台执行编排。"},
}

ADMIN_TABLES: dict[str, dict[str, Any]] = {
    # User
    "users": {"model": User, "name": "用户", "editable": True, "group": "user", "description": "维护后台用户账号和基础资料。"},
    "auth_sessions": {"model": AuthSession, "name": "登录会话", "editable": False, "group": "user", "description": "查看历史登录会话和鉴权信息。"},
    "user_preferences": {"model": UserPreference, "name": "用户偏好", "editable": True, "group": "user", "description": "管理用户个性化偏好配置。"},

    # Portfolio
    "portfolios": {"model": Portfolio, "name": "组合", "editable": True, "group": "portfolio", "description": "投资组合主表，适合维护组合基础信息。"},
    "portfolio_profiles": {"model": PortfolioProfile, "name": "组合档案", "editable": True, "group": "portfolio", "description": "组合扩展档案和标签说明。"},
    "holdings": {"model": Holding, "name": "持仓", "editable": True, "group": "portfolio", "description": "组合持仓记录，可配合筛选定位单条资产。"},
    "notifications": {"model": Notification, "name": "提醒", "editable": True, "group": "portfolio", "description": "系统提醒和消息通知明细。"},
    "ai_reports": {"model": AIReport, "name": "AI日报", "editable": False, "group": "portfolio", "description": "AI 生成的日报内容，默认只读。"},

    # Market
    "securities": {"model": Security, "name": "证券主表", "editable": True, "group": "market", "description": "统一证券主数据入口。"},
    "security_master_a_share": {"model": AShareSecurity, "name": "A股证券", "editable": True, "group": "market", "description": "A 股证券主数据。"},
    "security_master_hk_stock": {"model": HKStockSecurity, "name": "港股证券", "editable": True, "group": "market", "description": "港股证券主数据。"},
    "security_master_us_stock": {"model": USStockSecurity, "name": "美股证券", "editable": True, "group": "market", "description": "美股证券主数据。"},
    "security_master_cn_public_fund": {"model": ASharePublicFund, "name": "公募基金", "editable": True, "group": "market", "description": "公募基金基础信息。"},
    "security_industry_map": {"model": SecurityIndustryMap, "name": "行业映射", "editable": True, "group": "market", "description": "证券与行业映射关系。"},
    "trade_calendar": {"model": TradeCalendar, "name": "交易日历", "editable": True, "group": "market", "description": "交易所开闭市日历。"},
    "security_price_daily": {"model": SecurityPriceDaily, "name": "日线行情", "editable": True, "group": "market", "description": "证券日线行情历史表。"},

    # Snapshot
    "price_snapshots": {"model": PriceSnapshot, "name": "价格快照", "editable": False, "group": "snapshot", "description": "运行中写入的价格快照记录。"},
    "portfolio_daily_snapshots": {"model": PortfolioDailySnapshot, "name": "组合日快照", "editable": False, "group": "snapshot", "description": "组合维度的每日快照。"},
    "holding_daily_snapshots": {"model": HoldingDailySnapshot, "name": "持仓日快照", "editable": False, "group": "snapshot", "description": "持仓维度的每日快照。"},
    "risk_events": {"model": RiskEvent, "name": "风险事件", "editable": False, "group": "snapshot", "description": "系统识别的风险事件清单。"},
    "sync_job_logs": {"model": SyncJobLog, "name": "同步日志", "editable": False, "group": "snapshot", "description": "同步与调度的执行日志（details 列展示每条持仓的变更详情）。"},

    # Benchmark
    "benchmark_info": {"model": BenchmarkInfo, "name": "基准指数", "editable": True, "group": "market", "description": "基准指数基础信息配置表。"},
    "benchmark_quotes": {"model": BenchmarkQuote, "name": "基准行情", "editable": True, "group": "market", "description": "基准指数日线行情历史表。"},

    # Scheduler
    "scheduled_jobs": {"model": ScheduledJob, "name": "定时任务", "editable": True, "group": "scheduler", "description": "后台 Cron 调度任务配置表。"},
}

_READ_ONLY_FIELDS = {"created_at", "updated_at"}


def _get_pk_columns(model: type[Base]) -> list[str]:
    """Return primary key column names for a model."""
    mapper = inspect(model)
    return [col.name for col in mapper.primary_key]


def _get_column_kind(col) -> str:
    t = col.type
    if isinstance(t, String):
        return "string"
    if isinstance(t, Integer):
        return "integer"
    if hasattr(t, "python_type"):
        try:
            pt = t.python_type
            if pt is int:
                return "integer"
            if pt is float:
                return "float"
            if pt is bool:
                return "boolean"
            if pt is date:
                return "date"
            if pt is datetime:
                return "datetime"
        except Exception:
            pass

    type_str = str(t).lower()
    if "json" in type_str:
        return "json"
    if "text" in type_str and "varchar" not in type_str:
        return "text"
    if "text" in type_str or "varchar" in type_str or "char" in type_str:
        return "string"
    if "float" in type_str or "numeric" in type_str or "decimal" in type_str or "double" in type_str:
        return "float"
    if "bigint" in type_str:
        return "integer"
    if "boolean" in type_str or "bool" in type_str or "tinyint(1)" in type_str:
        return "boolean"
    return "string"


def _get_columns_info(model: type[Base]) -> list[dict[str, Any]]:
    """Introspect model columns for schema exposure."""
    mapper = inspect(model)
    cols: list[dict[str, Any]] = []
    for col in mapper.columns:
        info = {
            "name": col.name,
            "type": str(col.type),
            "nullable": col.nullable,
            "primary_key": col.primary_key,
            "foreign_keys": [str(fk) for fk in col.foreign_keys],
        }
        info["kind"] = _get_column_kind(col)
        cols.append(info)
    return cols


def _serialize_value(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, (list, dict)):
        return value
    return value


def _row_to_dict(row: Base, columns: list[str]) -> dict[str, Any]:
    d: dict[str, Any] = {}
    for col in columns:
        d[col] = _serialize_value(getattr(row, col, None))
    return d


def _set_value(model: type[Base], col_name: str, raw: Any) -> Any:
    """Convert frontend raw value to SQLAlchemy-compatible value."""
    if raw is None:
        return None
    mapper = inspect(model)
    col = mapper.columns.get(col_name)
    if col is None:
        return raw
    t = col.type
    type_str = str(t).lower()
    if "json" in type_str:
        if isinstance(raw, str):
            return json.loads(raw)
        return raw
    if "boolean" in type_str or "bool" in type_str or "tinyint(1)" in type_str:
        if isinstance(raw, bool):
            return raw
        return str(raw).lower() in ("true", "1", "yes", "on")
    if "date" in type_str and "time" not in type_str:
        if isinstance(raw, str) and raw:
            return date.fromisoformat(raw)
        return raw
    if "datetime" in type_str or "timestamp" in type_str:
        if isinstance(raw, str) and raw:
            # Handle both ISO format with/without timezone
            return datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return raw
    if "float" in type_str or "numeric" in type_str or "decimal" in type_str or "double" in type_str:
        if raw == "":
            return None
        return float(raw)
    if "int" in type_str or "bigint" in type_str:
        if raw == "":
            return None
        return int(raw)
    return raw


def _apply_keyword_filter(query, model: type[Base], keyword: str):
    keyword = keyword.strip()
    if not keyword:
        return query

    mapper = inspect(model)
    searchable_columns = [
        cast(col, String).ilike(f"%{keyword}%")
        for col in mapper.columns
        if _get_column_kind(col) in {"string", "text", "json"}
    ]

    if not searchable_columns:
        searchable_columns = [cast(col, String).ilike(f"%{keyword}%") for col in list(mapper.columns)[:3]]

    return query.filter(or_(*searchable_columns))


def _apply_field_filter(query, model: type[Base], field_name: str, operator: str, raw_value: str):
    if not field_name or raw_value == "":
        return query

    mapper = inspect(model)
    col = mapper.columns.get(field_name)
    if col is None:
        return query

    kind = _get_column_kind(col)
    operator = operator or "contains"

    try:
        if kind in {"string", "text", "json"}:
            value = str(raw_value)
            text_col = cast(col, String)
            if operator == "eq":
                return query.filter(text_col == value)
            if operator == "starts":
                return query.filter(text_col.ilike(f"{value}%"))
            if operator == "ends":
                return query.filter(text_col.ilike(f"%{value}"))
            return query.filter(text_col.ilike(f"%{value}%"))

        if kind == "boolean":
            parsed = str(raw_value).lower() in {"true", "1", "yes", "on", "是", "启用"}
            return query.filter(col == parsed)

        parsed = _set_value(model, field_name, raw_value)
        if operator == "gt":
            return query.filter(col > parsed)
        if operator == "gte":
            return query.filter(col >= parsed)
        if operator == "lt":
            return query.filter(col < parsed)
        if operator == "lte":
            return query.filter(col <= parsed)
        return query.filter(col == parsed)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"筛选字段 {field_name} 参数错误: {exc}")


# ------------------------------------------------------------------
# Endpoints
# ------------------------------------------------------------------

@router.get("/tables")
def list_tables(current_user=Depends(get_current_user)) -> list[dict[str, Any]]:
    result = []
    for key, meta in ADMIN_TABLES.items():
        model = meta["model"]
        pks = _get_pk_columns(model)
        cols = _get_columns_info(model)
        group = meta.get("group", "market")
        group_meta = TABLE_GROUPS.get(group, {"label": "数据管理", "description": ""})
        result.append({
            "key": key,
            "name": meta["name"],
            "editable": meta.get("editable", True),
            "group": group,
            "group_label": group_meta["label"],
            "group_description": group_meta["description"],
            "description": meta.get("description", ""),
            "primary_keys": pks,
            "columns": cols,
        })
    return result


@router.get("/{table}")
def list_rows(
    table: str,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    sort: str = Query(default=""),
    order: str = Query(default="desc"),
    keyword: str = Query(default=""),
    filter_field: str = Query(default=""),
    filter_operator: str = Query(default="contains"),
    filter_value: str = Query(default=""),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict[str, Any]:
    meta = ADMIN_TABLES.get(table)
    if not meta:
        raise HTTPException(status_code=404, detail="表不存在")
    model = meta["model"]
    query = db.query(model)
    mapper = inspect(model)

    query = _apply_keyword_filter(query, model, keyword)
    query = _apply_field_filter(query, model, filter_field, filter_operator, filter_value)

    # Sorting
    if sort:
        if sort in mapper.columns:
            col = mapper.columns[sort]
            query = query.order_by(desc(col) if order == "desc" else asc(col))
    elif "updated_at" in mapper.columns:
        query = query.order_by(desc(mapper.columns["updated_at"]))
    elif "created_at" in mapper.columns:
        query = query.order_by(desc(mapper.columns["created_at"]))

    total = query.count()
    rows = query.offset((page - 1) * page_size).limit(page_size).all()

    col_names = [c["name"] for c in _get_columns_info(model)]
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [_row_to_dict(r, col_names) for r in rows],
    }


@router.post("/{table}")
def create_row(
    table: str,
    payload: dict[str, Any],
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict[str, Any]:
    meta = ADMIN_TABLES.get(table)
    if not meta:
        raise HTTPException(status_code=404, detail="表不存在")
    if not meta.get("editable", True):
        raise HTTPException(status_code=403, detail="该表不允许直接修改")
    model = meta["model"]

    row = model()
    mapper = inspect(model)
    for col_name, raw in payload.items():
        if col_name in _READ_ONLY_FIELDS:
            continue
        if col_name not in mapper.columns:
            continue
        try:
            setattr(row, col_name, _set_value(model, col_name, raw))
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"字段 {col_name} 格式错误: {exc}")

    db.add(row)
    db.commit()
    db.refresh(row)

    col_names = [c["name"] for c in _get_columns_info(model)]
    return _row_to_dict(row, col_names)


@router.get("/{table}/{id}")
def get_row(
    table: str,
    id: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict[str, Any]:
    meta = ADMIN_TABLES.get(table)
    if not meta:
        raise HTTPException(status_code=404, detail="表不存在")
    model = meta["model"]
    row = db.get(model, id)
    if not row:
        raise HTTPException(status_code=404, detail="记录不存在")
    col_names = [c["name"] for c in _get_columns_info(model)]
    return _row_to_dict(row, col_names)


@router.put("/{table}/{id}")
def update_row(
    table: str,
    id: str,
    payload: dict[str, Any],
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict[str, Any]:
    meta = ADMIN_TABLES.get(table)
    if not meta:
        raise HTTPException(status_code=404, detail="表不存在")
    if not meta.get("editable", True):
        raise HTTPException(status_code=403, detail="该表不允许直接修改")
    model = meta["model"]
    row = db.get(model, id)
    if not row:
        raise HTTPException(status_code=404, detail="记录不存在")

    mapper = inspect(model)
    for col_name, raw in payload.items():
        if col_name in _READ_ONLY_FIELDS:
            continue
        if col_name not in mapper.columns:
            continue
        # Skip PK on update
        col = mapper.columns[col_name]
        if col.primary_key:
            continue
        try:
            setattr(row, col_name, _set_value(model, col_name, raw))
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"字段 {col_name} 格式错误: {exc}")

    db.commit()
    db.refresh(row)
    col_names = [c["name"] for c in _get_columns_info(model)]
    return _row_to_dict(row, col_names)


@router.delete("/{table}/{id}")
def delete_row(
    table: str,
    id: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict[str, str]:
    meta = ADMIN_TABLES.get(table)
    if not meta:
        raise HTTPException(status_code=404, detail="表不存在")
    if not meta.get("editable", True):
        raise HTTPException(status_code=403, detail="该表不允许直接修改")
    model = meta["model"]
    row = db.get(model, id)
    if not row:
        raise HTTPException(status_code=404, detail="记录不存在")
    db.delete(row)
    db.commit()
    return {"message": "删除成功"}
