from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import CryptoAsset, CryptoLatestQuote, UserCryptoHolding
from ..settings import settings
from .coingecko_client import CoinGeckoClient


class CryptoPortfolioService:
    def __init__(self, db: Session):
        self.db = db

    def create_holding(
        self,
        user_id: str,
        coingecko_id: str,
        amount: float,
        avg_cost_usd: float,
        remark: str | None = None,
    ) -> UserCryptoHolding:
        asset = self.db.scalar(
            select(CryptoAsset).where(CryptoAsset.coingecko_id == coingecko_id)
        )
        if not asset:
            raise ValueError(f"币种不存在: {coingecko_id}")

        holding = UserCryptoHolding(
            user_id=user_id,
            coingecko_id=coingecko_id,
            symbol=asset.symbol,
            name=asset.name,
            amount=amount,
            avg_cost_usd=avg_cost_usd,
            remark=remark,
        )
        self.db.add(holding)
        self.db.commit()
        self.db.refresh(holding)
        return holding

    def update_holding(
        self,
        holding_id: str,
        amount: float | None = None,
        avg_cost_usd: float | None = None,
        remark: str | None = None,
    ) -> UserCryptoHolding:
        holding = self.db.get(UserCryptoHolding, holding_id)
        if not holding:
            raise ValueError("持仓不存在")

        if amount is not None:
            holding.amount = amount
        if avg_cost_usd is not None:
            holding.avg_cost_usd = avg_cost_usd
        if remark is not None:
            holding.remark = remark

        self.db.commit()
        self.db.refresh(holding)
        return holding

    def delete_holding(self, holding_id: str) -> None:
        holding = self.db.get(UserCryptoHolding, holding_id)
        if not holding:
            raise ValueError("持仓不存在")
        self.db.delete(holding)
        self.db.commit()

    def _build_holding_row(
        self,
        holding: UserCryptoHolding,
        quote_map: dict[str, dict[str, Any]],
    ) -> dict[str, Any]:
        q = quote_map.get(holding.coingecko_id, {})
        price = q.get("usd")
        mcap = q.get("usd_market_cap")
        vol = q.get("usd_24h_vol")
        change = q.get("usd_24h_change")
        last_updated_ts = q.get("last_updated_at")

        cost_value = float(holding.amount) * float(holding.avg_cost_usd)
        market_value = float(holding.amount) * float(price) if price is not None else None
        pnl = (market_value - cost_value) if market_value is not None else None
        pnl_pct = (pnl / cost_value * 100) if pnl is not None and cost_value != 0 else None

        last_updated = None
        if last_updated_ts:
            try:
                last_updated = datetime.fromtimestamp(last_updated_ts).isoformat()
            except Exception:
                pass

        return {
            "id": holding.id,
            "coingecko_id": holding.coingecko_id,
            "symbol": holding.symbol,
            "name": holding.name,
            "amount": float(holding.amount),
            "avg_cost_usd": float(holding.avg_cost_usd),
            "current_price_usd": price,
            "market_value_usd": market_value,
            "cost_value_usd": cost_value,
            "pnl_usd": pnl,
            "pnl_pct": pnl_pct,
            "change_24h_pct": change,
            "volume_24h_usd": vol,
            "market_cap_usd": mcap,
            "last_updated_at": last_updated,
            "remark": holding.remark,
        }

    async def list_holdings_with_quotes(self, user_id: str) -> dict[str, Any]:
        """查询用户全部持仓，并批量获取实时价格。"""
        holdings = self.db.scalars(
            select(UserCryptoHolding).where(UserCryptoHolding.user_id == user_id)
        ).all()

        if not holdings:
            return {"holdings": [], "summary": self._empty_summary()}

        # 先尝试用本地缓存
        coingecko_ids = [h.coingecko_id for h in holdings]
        cached_quotes = self.db.scalars(
            select(CryptoLatestQuote).where(CryptoLatestQuote.coingecko_id.in_(coingecko_ids))
        ).all()
        quote_map: dict[str, dict[str, Any]] = {}
        for cq in cached_quotes:
            quote_map[cq.coingecko_id] = {
                "usd": float(cq.price_usd) if cq.price_usd is not None else None,
                "usd_market_cap": float(cq.market_cap_usd) if cq.market_cap_usd is not None else None,
                "usd_24h_vol": float(cq.volume_24h_usd) if cq.volume_24h_usd is not None else None,
                "usd_24h_change": float(cq.change_24h_pct) if cq.change_24h_pct is not None else None,
            }

        # 如果启用了 CoinGecko，批量拉取实时价格并更新缓存
        missing_ids = [cid for cid in coingecko_ids if cid not in quote_map]
        if settings.coingecko_enabled and missing_ids:
            client = CoinGeckoClient()
            try:
                fresh = await client.get_simple_prices(missing_ids)
                quote_map.update(fresh)
                # 回写缓存
                for cid, data in fresh.items():
                    cq = self.db.scalar(
                        select(CryptoLatestQuote).where(CryptoLatestQuote.coingecko_id == cid)
                    )
                    price = data.get("usd")
                    mcap = data.get("usd_market_cap")
                    vol = data.get("usd_24h_vol")
                    change = data.get("usd_24h_change")
                    last_ts = data.get("last_updated_at")

                    if cq:
                        if price is not None:
                            cq.price_usd = price
                        if mcap is not None:
                            cq.market_cap_usd = mcap
                        if vol is not None:
                            cq.volume_24h_usd = vol
                        if change is not None:
                            cq.change_24h_pct = change
                        if last_ts:
                            cq.last_updated_at = datetime.fromtimestamp(last_ts)
                    else:
                        self.db.add(
                            CryptoLatestQuote(
                                coingecko_id=cid,
                                price_usd=price,
                                market_cap_usd=mcap,
                                volume_24h_usd=vol,
                                change_24h_pct=change,
                                last_updated_at=datetime.fromtimestamp(last_ts) if last_ts else None,
                                source="coingecko",
                            )
                        )
                self.db.commit()
            except Exception:
                pass
            finally:
                await client.close()

        rows = [self._build_holding_row(h, quote_map) for h in holdings]
        summary = self._calc_summary(rows)
        return {"holdings": rows, "summary": summary}

    def _empty_summary(self) -> dict[str, Any]:
        return {
            "total_market_value_usd": 0,
            "total_cost_usd": 0,
            "total_pnl_usd": 0,
            "total_pnl_pct": 0,
        }

    def _calc_summary(self, rows: list[dict[str, Any]]) -> dict[str, Any]:
        total_mv = sum(r["market_value_usd"] or 0 for r in rows)
        total_cost = sum(r["cost_value_usd"] or 0 for r in rows)
        total_pnl = total_mv - total_cost
        total_pnl_pct = (total_pnl / total_cost * 100) if total_cost != 0 else 0
        return {
            "total_market_value_usd": round(total_mv, 2),
            "total_cost_usd": round(total_cost, 2),
            "total_pnl_usd": round(total_pnl, 2),
            "total_pnl_pct": round(total_pnl_pct, 2),
        }
