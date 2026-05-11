from __future__ import annotations

from dataclasses import dataclass

import httpx
from fastapi import HTTPException, status

from ..settings import settings


@dataclass(frozen=True)
class WechatSession:
    openid: str
    session_key: str
    unionid: str | None = None


class WechatMiniProgramClient:
    def __init__(self) -> None:
        self.appid = settings.wechat_miniprogram_appid
        self.secret = settings.wechat_miniprogram_secret
        self.base_url = settings.wechat_api_base_url
        self.timeout = settings.wechat_api_timeout

    def code_to_session(self, code: str) -> WechatSession:
        if not self.appid or not self.secret:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="微信小程序 AppID/Secret 未配置",
            )

        try:
            response = httpx.get(
                f"{self.base_url}/sns/jscode2session",
                params={
                    "appid": self.appid,
                    "secret": self.secret,
                    "js_code": code,
                    "grant_type": "authorization_code",
                },
                timeout=self.timeout,
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"微信登录服务请求失败：{exc}",
            ) from exc

        payload = response.json()
        if payload.get("errcode"):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"微信登录失败：{payload.get('errmsg', 'invalid code')}",
            )

        openid = payload.get("openid")
        session_key = payload.get("session_key")
        if not openid or not session_key:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="微信登录返回缺少 openid/session_key")

        return WechatSession(
            openid=openid,
            session_key=session_key,
            unionid=payload.get("unionid"),
        )
