from __future__ import annotations

from hashlib import sha1

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..integrations.wechat_client import WechatMiniProgramClient
from ..models import AuthSession, User, UserPreference, WechatIdentity, utcnow
from ..schemas import AuthResponse, LoginRequest, RegisterRequest, UserProfile, WechatAuthResponse, WechatLoginRequest
from ..security import create_session, get_current_session, get_current_user, hash_password, hash_token, verify_password
from ..settings import settings

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _validate_mobile(mobile: str) -> str:
    cleaned = "".join(char for char in mobile if char.isdigit())
    if len(cleaned) < 6:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="手机号格式不正确")
    return cleaned


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)) -> AuthResponse:
    mobile = _validate_mobile(payload.mobile)
    if len(payload.password) < 6:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="密码至少需要 6 位")

    existing = db.scalars(select(User).where(User.mobile == mobile)).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="该手机号已注册")

    user = User(
        mobile=mobile,
        nickname=payload.nickname.strip() or mobile[-4:],
        password_hash=hash_password(payload.password),
        timezone=payload.timezone,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token, expires_at = create_session(db, user, request)
    return AuthResponse(token=token, expires_at=expires_at, user=UserProfile.model_validate(user))


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)) -> AuthResponse:
    mobile = _validate_mobile(payload.mobile)
    user = db.scalars(select(User).where(User.mobile == mobile, User.status == "active")).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="手机号或密码错误")

    token, expires_at = create_session(db, user, request)
    db.refresh(user)
    return AuthResponse(token=token, expires_at=expires_at, user=UserProfile.model_validate(user))


def _wechat_placeholder_mobile(openid: str) -> str:
    return "wx" + sha1(openid.encode("utf-8")).hexdigest()[:18]


def _wechat_display_name(payload: WechatLoginRequest, openid: str) -> str:
    nickname = (payload.nickname or "").strip()
    if nickname:
        return nickname[:50]
    return f"微信用户{openid[-4:]}"


@router.post("/wechat/login", response_model=WechatAuthResponse)
def wechat_login(payload: WechatLoginRequest, request: Request, db: Session = Depends(get_db)) -> WechatAuthResponse:
    code = payload.code.strip()
    if not code:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="微信登录 code 不能为空")

    wx_session = WechatMiniProgramClient().code_to_session(code)
    appid = settings.wechat_miniprogram_appid
    now_nickname = _wechat_display_name(payload, wx_session.openid)

    identity = db.scalars(
        select(WechatIdentity).where(
            WechatIdentity.appid == appid,
            WechatIdentity.openid == wx_session.openid,
            WechatIdentity.bind_status == "active",
        )
    ).first()

    if not identity and wx_session.unionid:
        identity = db.scalars(
            select(WechatIdentity).where(
                WechatIdentity.unionid == wx_session.unionid,
                WechatIdentity.bind_status == "active",
            )
        ).first()

    is_new_user = False
    if identity:
        user = identity.user
        user.nickname = user.nickname or now_nickname
        identity.nickname = now_nickname
        identity.avatar_url = payload.avatar_url or identity.avatar_url
        identity.session_key_hash = hash_token(wx_session.session_key)
        identity.unionid = wx_session.unionid or identity.unionid
        identity.last_login_at = utcnow()
        identity.raw_profile = {
            "nickname": payload.nickname,
            "avatar_url": payload.avatar_url,
            "source": "miniprogram_login",
        }
    else:
        is_new_user = True
        user = User(
            mobile=_wechat_placeholder_mobile(wx_session.openid),
            nickname=now_nickname,
            password_hash=hash_password(hash_token(wx_session.openid)),
            timezone="Asia/Shanghai",
        )
        db.add(user)
        db.flush()
        db.add(UserPreference(user_id=user.id))
        identity = WechatIdentity(
            user_id=user.id,
            appid=appid,
            openid=wx_session.openid,
            unionid=wx_session.unionid,
            session_key_hash=hash_token(wx_session.session_key),
            nickname=now_nickname,
            avatar_url=payload.avatar_url,
            raw_profile={
                "nickname": payload.nickname,
                "avatar_url": payload.avatar_url,
                "source": "miniprogram_login",
            },
            last_login_at=utcnow(),
        )
        db.add(identity)

    db.commit()
    db.refresh(user)

    token, expires_at = create_session(db, user, request)
    return WechatAuthResponse(
        token=token,
        expires_at=expires_at,
        user=UserProfile.model_validate(user),
        is_new_user=is_new_user,
        openid_bound=True,
    )


@router.get("/me", response_model=UserProfile)
def me(current_user: User = Depends(get_current_user)) -> UserProfile:
    return UserProfile.model_validate(current_user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
def logout(current_session: AuthSession = Depends(get_current_session), db: Session = Depends(get_db)) -> Response:
    db.delete(current_session)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
