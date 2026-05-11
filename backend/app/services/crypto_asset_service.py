from __future__ import annotations

import json
from typing import Any

from sqlalchemy import select, or_, func
from sqlalchemy.orm import Session

from ..models import CryptoAsset, CryptoLatestQuote
from ..settings import settings
from .coingecko_client import CoinGeckoClient


class CryptoAssetService:
    def __init__(self, db: Session):
        self.db = db

    async def sync_coin_list(self) -> dict[str, int]:
        """同步 CoinGecko 币种主数据到 crypto_assets。"""
        if not settings.coingecko_enabled:
            return {"upserted": 0, "skipped": 0}

        client = CoinGeckoClient()
        try:
            coins = await client.get_coin_list(include_platform=True)
        except Exception:
            return {"upserted": 0, "skipped": 0, "error": "fetch failed"}
        finally:
            await client.close()

        upserted = 0
        for coin in coins:
            coingecko_id = str(coin.get("id") or "").strip()
            symbol = str(coin.get("symbol") or "").strip().upper()
            name = str(coin.get("name") or "").strip()
            if not coingecko_id or not symbol:
                continue

            platforms = coin.get("platforms")
            platforms_json = json.dumps(platforms, ensure_ascii=False) if platforms else None

            existing = self.db.scalar(
                select(CryptoAsset).where(CryptoAsset.coingecko_id == coingecko_id)
            )
            if existing:
                existing.symbol = symbol
                existing.name = name
                existing.platforms_json = platforms_json
                existing.is_active = True
            else:
                self.db.add(
                    CryptoAsset(
                        coingecko_id=coingecko_id,
                        symbol=symbol,
                        name=name,
                        platforms_json=platforms_json,
                        is_active=True,
                        source="coingecko",
                    )
                )
                upserted += 1

        self.db.commit()
        return {"upserted": upserted, "total": len(coins)}

    async def sync_top_markets(self, pages: int = 4) -> dict[str, int]:
        """同步前 N 页热门币种的市场数据到 crypto_assets 和 crypto_latest_quotes。"""
        if not settings.coingecko_enabled:
            return {"updated_assets": 0, "updated_quotes": 0}

        client = CoinGeckoClient()
        updated_assets = 0
        updated_quotes = 0

        try:
            for page in range(1, pages + 1):
                try:
                    markets = await client.get_markets(page=page, per_page=250)
                except Exception:
                    break
                if not markets:
                    break

                for item in markets:
                    coingecko_id = str(item.get("id") or "").strip()
                    symbol = str(item.get("symbol") or "").strip().upper()
                    name = str(item.get("name") or "").strip()
                    if not coingecko_id:
                        continue

                    image = item.get("image")
                    rank = item.get("market_cap_rank")

                    # 更新/创建 crypto_asset
                    asset = self.db.scalar(
                        select(CryptoAsset).where(CryptoAsset.coingecko_id == coingecko_id)
                    )
                    if asset:
                        asset.symbol = symbol or asset.symbol
                        asset.name = name or asset.name
                        asset.image_url = image or asset.image_url
                        asset.market_cap_rank = rank if rank is not None else asset.market_cap_rank
                        asset.is_active = True
                    else:
                        self.db.add(
                            CryptoAsset(
                                coingecko_id=coingecko_id,
                                symbol=symbol,
                                name=name,
                                image_url=image,
                                market_cap_rank=rank,
                                is_active=True,
                                source="coingecko",
                            )
                        )
                    updated_assets += 1

                    # 更新/创建 crypto_latest_quote
                    quote = self.db.scalar(
                        select(CryptoLatestQuote).where(CryptoLatestQuote.coingecko_id == coingecko_id)
                    )
                    price = item.get("current_price")
                    mcap = item.get("market_cap")
                    vol = item.get("total_volume")
                    change_24h = item.get("price_change_percentage_24h_in_currency") or item.get("price_change_percentage_24h")

                    if quote:
                        if price is not None:
                            quote.price_usd = price
                        if mcap is not None:
                            quote.market_cap_usd = mcap
                        if vol is not None:
                            quote.volume_24h_usd = vol
                        if change_24h is not None:
                            quote.change_24h_pct = change_24h
                        quote.source = "coingecko"
                    else:
                        self.db.add(
                            CryptoLatestQuote(
                                coingecko_id=coingecko_id,
                                price_usd=price,
                                market_cap_usd=mcap,
                                volume_24h_usd=vol,
                                change_24h_pct=change_24h,
                                source="coingecko",
                            )
                        )
                    updated_quotes += 1

                self.db.commit()
                if len(markets) < 250:
                    break
        finally:
            await client.close()

        return {"updated_assets": updated_assets, "updated_quotes": updated_quotes}

    def deduplicate_by_rank(self) -> dict[str, int]:
        """按 market_cap_rank 去重：每个 symbol 保留 rank 最小（非 NULL）的记录，
        如果都没有 rank，保留 coingecko_id 最短的。"""
        dup_symbols = self.db.execute(
            select(CryptoAsset.symbol)
            .group_by(CryptoAsset.symbol)
            .having(func.count() > 1)
        ).all()

        deleted = 0
        for (sym,) in dup_symbols:
            rows = self.db.scalars(
                select(CryptoAsset)
                .where(CryptoAsset.symbol == sym)
                .order_by(
                    CryptoAsset.market_cap_rank.is_(None).asc(),
                    CryptoAsset.market_cap_rank.asc(),
                    func.length(CryptoAsset.coingecko_id).asc(),
                )
            ).all()
            if len(rows) > 1:
                for row in rows[1:]:
                    self.db.delete(row)
                    deleted += 1

        self.db.commit()
        return {"deleted": deleted, "duplicate_symbols": len(dup_symbols)}

    def search_assets(self, keyword: str, limit: int = 20) -> list[dict[str, Any]]:
        """从本地 crypto_assets 搜索币种。"""
        kw = keyword.strip().upper()
        if not kw:
            return []

        # 优先 exact symbol 匹配
        exact = self.db.scalars(
            select(CryptoAsset)
            .where(CryptoAsset.symbol == kw, CryptoAsset.is_active == True)
            .order_by(CryptoAsset.market_cap_rank.asc().nullslast())
            .limit(limit)
        ).all()

        exact_ids = {a.id for a in exact}
        remaining_limit = max(0, limit - len(exact))

        fuzzy: list[CryptoAsset] = []
        if remaining_limit > 0:
            fuzzy = self.db.scalars(
                select(CryptoAsset)
                .where(
                    CryptoAsset.is_active == True,
                    or_(
                        CryptoAsset.symbol.ilike(f"%{kw}%"),
                        CryptoAsset.name.ilike(f"%{kw}%"),
                        CryptoAsset.coingecko_id.ilike(f"%{kw}%"),
                    ),
                    CryptoAsset.id.notin_(exact_ids) if exact_ids else True,
                )
                .order_by(CryptoAsset.market_cap_rank.asc().nullslast())
                .limit(remaining_limit)
            ).all()

        results = []
        for a in list(exact) + list(fuzzy):
            results.append({
                "coingecko_id": a.coingecko_id,
                "symbol": a.symbol,
                "name": a.name,
                "image_url": a.image_url,
                "market_cap_rank": a.market_cap_rank,
            })
        return results
