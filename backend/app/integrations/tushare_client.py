from __future__ import annotations

from typing import Optional

try:
    import pandas as pd
except ImportError:  # pragma: no cover - optional dependency at runtime
    pd = None

try:
    import tushare as ts
except ImportError:  # pragma: no cover - optional dependency at runtime
    ts = None


class TushareClient:
    def __init__(self, token: str, http_url: str = ""):
        if ts is None or pd is None:
            raise RuntimeError("未安装 tushare / pandas，请先安装依赖后再启用 Tushare 数据同步。")
        if not token:
            raise ValueError("未配置 TUSHARE_TOKEN")
        ts.set_token(token)
        self.pro = ts.pro_api()
        if http_url:
            # Support custom self-hosted Tushare gateway endpoints.
            self.pro._DataApi__http_url = http_url

    @staticmethod
    def _clean_params(**kwargs):
        return {key: value for key, value in kwargs.items() if value not in (None, "")}

    def stock_basic(
        self,
        exchange: str = "",
        list_status: str = "L",
        fields: str = (
            "ts_code,symbol,name,area,industry,fullname,enname,cnspell,"
            "market,exchange,curr_type,list_status,list_date,delist_date,"
            "is_hs,act_name,act_ent_type"
        ),
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ):
        return self.pro.stock_basic(**self._clean_params(
            exchange=exchange,
            list_status=list_status,
            fields=fields,
            limit=limit,
            offset=offset,
        ))

    def hk_basic(
        self,
        list_status: str = "L",
        fields: str = "",
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ):
        return self.pro.hk_basic(**self._clean_params(
            list_status=list_status,
            fields=fields,
            limit=limit,
            offset=offset,
        ))

    def us_basic(
        self,
        list_status: str = "L",
        fields: str = "",
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ):
        return self.pro.us_basic(**self._clean_params(
            list_status=list_status,
            fields=fields,
            limit=limit,
            offset=offset,
        ))

    def fund_basic(
        self,
        market: str = "E",
        status: str = "L",
        fields: str = "",
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ):
        return self.pro.fund_basic(**self._clean_params(
            market=market,
            status=status,
            fields=fields,
            limit=limit,
            offset=offset,
        ))

    def ths_index(
        self,
        exchange: str,
        type: str = "I",
        fields: str = "",
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ):
        return self.pro.ths_index(**self._clean_params(
            exchange=exchange,
            type=type,
            fields=fields,
            limit=limit,
            offset=offset,
        ))

    def ths_member(
        self,
        ts_code: str,
        fields: str = "",
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ):
        return self.pro.ths_member(**self._clean_params(
            ts_code=ts_code,
            fields=fields,
            limit=limit,
            offset=offset,
        ))

    def trade_cal(
        self,
        exchange: str = "SSE",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ):
        return self.pro.trade_cal(
            exchange=exchange,
            start_date=start_date,
            end_date=end_date,
        )

    def hk_tradecal(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ):
        return self.pro.hk_tradecal(
            **self._clean_params(
                start_date=start_date,
                end_date=end_date,
            )
        )

    def us_tradecal(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ):
        return self.pro.us_tradecal(
            **self._clean_params(
                start_date=start_date,
                end_date=end_date,
            )
        )

    def daily(
        self,
        trade_date: Optional[str] = None,
        ts_code: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ):
        return self.pro.daily(
            trade_date=trade_date,
            ts_code=ts_code,
            start_date=start_date,
            end_date=end_date,
        )

    def hk_daily(
        self,
        trade_date: Optional[str] = None,
        ts_code: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ):
        return self.pro.hk_daily(**self._clean_params(
            trade_date=trade_date,
            ts_code=ts_code,
            start_date=start_date,
            end_date=end_date,
            limit=limit,
            offset=offset,
        ))

    def us_daily(
        self,
        trade_date: Optional[str] = None,
        ts_code: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ):
        return self.pro.us_daily(**self._clean_params(
            trade_date=trade_date,
            ts_code=ts_code,
            start_date=start_date,
            end_date=end_date,
            limit=limit,
            offset=offset,
        ))

    def fund_daily(
        self,
        trade_date: Optional[str] = None,
        ts_code: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ):
        return self.pro.fund_daily(**self._clean_params(
            trade_date=trade_date,
            ts_code=ts_code,
            start_date=start_date,
            end_date=end_date,
            limit=limit,
            offset=offset,
        ))

    def adj_factor(
        self,
        ts_code: Optional[str] = None,
        trade_date: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ):
        return self.pro.adj_factor(
            ts_code=ts_code,
            trade_date=trade_date,
            start_date=start_date,
            end_date=end_date,
        )

    def pro_bar(
        self,
        ts_code: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        adj: Optional[str] = None,
        asset: str = "E",
        freq: str = "D",
        factors: Optional[list[str]] = None,
        adjfactor: bool = False,
    ):
        return ts.pro_bar(
            ts_code=ts_code,
            start_date=start_date,
            end_date=end_date,
            adj=adj,
            asset=asset,
            freq=freq,
            factors=factors,
            adjfactor=adjfactor,
        )
