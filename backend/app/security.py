from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from .database import get_db
from .models import AuthSession, User
from .settings import settings

SESSION_SCHEME = HTTPBearer(auto_error=False)


def _utcnow() -> datetime:
    return datetime.utcnow() + timedelta(hours=8)


def hash_password(password: str, salt: str | None = None) -> str:
    salt_value = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_value.encode("utf-8"), 120_000)
    return f"pbkdf2_sha256$120000${salt_value}${digest.hex()}"


def verify_password(password: str, password_hash: str) -> bool:
    try:
        algorithm, rounds, salt, digest = password_hash.split("$", 3)
    except ValueError:
        return False
    if algorithm != "pbkdf2_sha256":
        return False
    computed = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), int(rounds))
    return hmac.compare_digest(computed.hex(), digest)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(db: Session, user: User, request: Request | None = None) -> tuple[str, datetime]:
    raw_token = secrets.token_urlsafe(32)
    expires_at = _utcnow() + timedelta(days=settings.auth_session_days)
    session = AuthSession(
        user_id=user.id,
        token_hash=hash_token(raw_token),
        expires_at=expires_at,
        user_agent=request.headers.get("user-agent") if request else None,
    )
    user.last_login_at = _utcnow()
    db.add(session)
    db.commit()
    return raw_token, expires_at


def _unauthorized(detail: str = "Authentication required") -> HTTPException:
    return HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=detail)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(SESSION_SCHEME),
    db: Session = Depends(get_db),
) -> User:
    if not credentials or credentials.scheme.lower() != "bearer":
        raise _unauthorized()

    token_hash = hash_token(credentials.credentials)
    session = db.scalars(
        select(AuthSession).where(AuthSession.token_hash == token_hash, AuthSession.expires_at > _utcnow())
    ).first()
    if not session:
        raise _unauthorized("Session expired or invalid")

    session.last_used_at = _utcnow()
    db.commit()
    db.refresh(session)
    return session.user


def get_current_session(
    credentials: HTTPAuthorizationCredentials | None = Depends(SESSION_SCHEME),
    db: Session = Depends(get_db),
) -> AuthSession:
    if not credentials or credentials.scheme.lower() != "bearer":
        raise _unauthorized()

    token_hash = hash_token(credentials.credentials)
    session = db.scalars(
        select(AuthSession).where(AuthSession.token_hash == token_hash, AuthSession.expires_at > _utcnow())
    ).first()
    if not session:
        raise _unauthorized("Session expired or invalid")
    return session

