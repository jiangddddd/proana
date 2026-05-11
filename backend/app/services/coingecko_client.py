from __future__ import annotations

import asyncio
from typing import Any

import httpx

from ..settings import settings


class CoinGeckoClient:
    def __init__(self) -> None:
        self.base_url = settings.coingecko_base_url.rstrip("/")
        self.api_key = settings.coingecko_api_key
        self.timeout = settings.coingecko_timeout
        self.batch_size = settings.coingecko_batch_size
        self._client: httpx.AsyncClient | None = None

    @property
    def client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            headers = {"Content-Type": "application/json"}
            if self.api_key:
                headers["x-cg-demo-api-key"] = self.api_key
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                headers=headers,
                timeout=httpx.Timeout(self.timeout),
                follow_redirects=True,
            )
        return self._client

    async def _get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        try:
            resp = await self.client.get(path, params=params)
        except httpx.TimeoutException as exc:
            raise RuntimeError(f"CoinGecko timeout: {exc}") from exc
        except httpx.NetworkError as exc:
            raise RuntimeError(f"CoinGecko network error: {exc}") from exc
        except Exception as exc:
            raise RuntimeError(f"CoinGecko request failed: {exc}") from exc

        if resp.status_code == 429:
            raise RuntimeError("CoinGecko rate limited (429). Please retry later.")
        if resp.status_code >= 500:
            raise RuntimeError(f"CoinGecko server error {resp.status_code}.")
        if resp.status_code != 200:
            raise RuntimeError(f"CoinGecko HTTP {resp.status_code}: {resp.text[:200]}")

        try:
            return resp.json()
        except Exception as exc:
            raise RuntimeError(f"CoinGecko invalid JSON: {exc}") from exc

    async def get_coin_list(self, include_platform: bool = True) -> list[dict[str, Any]]:
        """获取所有支持的币种列表。"""
        data = await self._get("/coins/list", {"include_platform": str(include_platform).lower()})
        if not isinstance(data, list):
            raise RuntimeError("Unexpected response format from /coins/list")
        return data

    async def get_markets(
        self,
        page: int = 1,
        per_page: int = 250,
        vs_currency: str = "usd",
    ) -> list[dict[str, Any]]:
        """获取市场数据（价格、市值、成交量、涨跌幅等）。"""
        params = {
            "vs_currency": vs_currency,
            "order": "market_cap_desc",
            "per_page": per_page,
            "page": page,
            "price_change_percentage": "1h,24h,7d",
        }
        data = await self._get("/coins/markets", params)
        if not isinstance(data, list):
            raise RuntimeError("Unexpected response format from /coins/markets")
        return data

    async def get_simple_prices(
        self,
        ids: list[str],
        vs_currency: str = "usd",
    ) -> dict[str, dict[str, Any]]:
        """批量获取实时价格。ids 超过 batch_size 时自动切分。"""
        if not ids:
            return {}

        results: dict[str, dict[str, Any]] = {}
        for i in range(0, len(ids), self.batch_size):
            batch = ids[i : i + self.batch_size]
            params = {
                "ids": ",".join(batch),
                "vs_currencies": vs_currency,
                "include_market_cap": "true",
                "include_24hr_vol": "true",
                "include_24hr_change": "true",
                "include_last_updated_at": "true",
            }
            data = await self._get("/simple/price", params)
            if isinstance(data, dict):
                results.update(data)
            # 批次间短暂间隔，避免触发限流
            if i + self.batch_size < len(ids):
                await asyncio.sleep(0.5)
        return results

    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    async def __aenter__(self) -> "CoinGeckoClient":
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.close()
