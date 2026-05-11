from __future__ import annotations

from datetime import datetime, timedelta
from uuid import uuid4

from sqlalchemy.orm import DeclarativeBase


def utcnow() -> datetime:
    return datetime.utcnow() + timedelta(hours=8)


def new_id() -> str:
    return uuid4().hex


class Base(DeclarativeBase):
    pass

