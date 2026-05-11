from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..database import get_db
from ..security import get_current_user
from ..services.coingecko_client import CoinGeckoClient
from ..services.crypto_asset_service import CryptoAssetService
from ..services.crypto_portfolio_service import CryptoPortfolioService

router = APIRouter(prefix="/api")


def _ok(data: Any = None, message: str = "") -> dict[str, Any]:
    return {"success": True, "data": data, "message": message}


# ------------------------------------------------------------------
# Crypto Asset Search & Sync
# ------------------------------------------------------------------

@router.get("/crypto/assets/search")
async def search_crypto_assets(
    keyword: str = "",
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict[str, Any]:
    service = CryptoAssetService(db)
    results = service.search_assets(keyword, limit=limit)
    return _ok(data=results)


@router.post("/crypto/assets/sync")
async def sync_crypto_assets(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict[str, Any]:
    service = CryptoAssetService(db)
    result = await service.sync_coin_list()
    return _ok(data=result, message="币种库同步完成")


@router.post("/crypto/markets/sync")
async def sync_crypto_markets(
    pages: int = 4,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict[str, Any]:
    service = CryptoAssetService(db)
    result = await service.sync_top_markets(pages=pages)
    return _ok(data=result, message="市场数据同步完成")


# ------------------------------------------------------------------
# Real-time Quotes
# ------------------------------------------------------------------

@router.get("/crypto/quotes")
async def get_crypto_quotes(
    ids: str = "",
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict[str, Any]:
    if not ids:
        return _ok(data={})
    coin_ids = [c.strip() for c in ids.split(",") if c.strip()]
    client = CoinGeckoClient()
    try:
        prices = await client.get_simple_prices(coin_ids)
        return _ok(data=prices)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    finally:
        await client.close()


# ------------------------------------------------------------------
# Crypto Holdings (Portfolio)
# ------------------------------------------------------------------

class CryptoHoldingCreate(BaseModel):
    coingecko_id: str = Field(..., min_length=1)
    amount: float = Field(..., gt=0)
    avg_cost_usd: float = Field(..., gt=0)
    remark: str | None = None


class CryptoHoldingUpdate(BaseModel):
    amount: float | None = Field(None, gt=0)
    avg_cost_usd: float | None = Field(None, gt=0)
    remark: str | None = None


@router.get("/portfolio/crypto-holdings")
async def list_crypto_holdings(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict[str, Any]:
    service = CryptoPortfolioService(db)
    result = await service.list_holdings_with_quotes(current_user.id)
    return _ok(data=result)


@router.post("/portfolio/crypto-holdings")
async def create_crypto_holding(
    payload: CryptoHoldingCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict[str, Any]:
    service = CryptoPortfolioService(db)
    try:
        holding = service.create_holding(
            user_id=current_user.id,
            coingecko_id=payload.coingecko_id,
            amount=payload.amount,
            avg_cost_usd=payload.avg_cost_usd,
            remark=payload.remark,
        )
        return _ok(data={
            "id": holding.id,
            "coingecko_id": holding.coingecko_id,
            "symbol": holding.symbol,
            "name": holding.name,
            "amount": float(holding.amount),
            "avg_cost_usd": float(holding.avg_cost_usd),
            "remark": holding.remark,
        }, message="持仓创建成功")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.put("/portfolio/crypto-holdings/{holding_id}")
async def update_crypto_holding(
    holding_id: str,
    payload: CryptoHoldingUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict[str, Any]:
    service = CryptoPortfolioService(db)
    try:
        holding = service.update_holding(
            holding_id=holding_id,
            amount=payload.amount,
            avg_cost_usd=payload.avg_cost_usd,
            remark=payload.remark,
        )
        return _ok(data={
            "id": holding.id,
            "coingecko_id": holding.coingecko_id,
            "symbol": holding.symbol,
            "name": holding.name,
            "amount": float(holding.amount),
            "avg_cost_usd": float(holding.avg_cost_usd),
            "remark": holding.remark,
        }, message="持仓更新成功")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.delete("/portfolio/crypto-holdings/{holding_id}")
async def delete_crypto_holding(
    holding_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict[str, Any]:
    service = CryptoPortfolioService(db)
    try:
        service.delete_holding(holding_id)
        return _ok(message="持仓删除成功")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
