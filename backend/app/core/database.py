from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.orm import Session, sessionmaker

from .config import settings

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

DATABASE_URL = settings.resolved_database_url
database_url = make_url(DATABASE_URL)

engine_kwargs: dict = {
    "future": True,
    "pool_pre_ping": True,
}
if database_url.drivername.startswith("sqlite"):
    engine_kwargs["connect_args"] = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, **engine_kwargs)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def _ensure_mysql_database_exists(url: URL) -> None:
    if not url.drivername.startswith("mysql") or not settings.mysql_auto_create_db:
        return

    admin_url = url.set(database=None)
    admin_engine = create_engine(admin_url, future=True, pool_pre_ping=True)
    charset = settings.mysql_charset or "utf8mb4"
    database_name = url.database or settings.mysql_database

    with admin_engine.begin() as connection:
        connection.execute(
            text(
                f"CREATE DATABASE IF NOT EXISTS `{database_name}` "
                f"CHARACTER SET {charset} COLLATE utf8mb4_unicode_ci"
            )
        )
    admin_engine.dispose()


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    from ..models import Base

    _ensure_mysql_database_exists(database_url)
    Base.metadata.create_all(bind=engine)

