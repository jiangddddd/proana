from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import HoldingDailySnapshot, PortfolioDailySnapshot, SyncJobLog, utcnow


class SnapshotRepository:
    def __init__(self, db: Session):
        self.db = db

    def create_job_log(self, job_name: str, job_date: date | None = None, payload: dict | None = None) -> SyncJobLog:
        job = SyncJobLog(
            job_name=job_name,
            job_date=job_date,
            status="running",
            payload=payload,
            started_at=utcnow(),
        )
        self.db.add(job)
        self.db.flush()
        return job

    def finish_job_log(
        self,
        job: SyncJobLog,
        status: str,
        rows_affected: int = 0,
        message: str | None = None,
        details: str | None = None,
    ) -> SyncJobLog:
        job.status = status
        job.rows_affected = rows_affected
        job.message = message
        job.details = details
        job.finished_at = utcnow()
        self.db.flush()
        return job

    def upsert_holding_snapshot(self, payload: dict) -> HoldingDailySnapshot:
        item = self.db.scalars(
            select(HoldingDailySnapshot).where(
                HoldingDailySnapshot.holding_id == payload["holding_id"],
                HoldingDailySnapshot.trade_date == payload["trade_date"],
            )
        ).first()
        if not item:
            item = HoldingDailySnapshot(**payload)
            self.db.add(item)
            self.db.flush()
            return item

        for field, value in payload.items():
            setattr(item, field, value)
        self.db.flush()
        return item

    def upsert_portfolio_snapshot(self, payload: dict) -> PortfolioDailySnapshot:
        item = self.db.scalars(
            select(PortfolioDailySnapshot).where(
                PortfolioDailySnapshot.portfolio_id == payload["portfolio_id"],
                PortfolioDailySnapshot.snapshot_date == payload["snapshot_date"],
            )
        ).first()
        if not item:
            item = PortfolioDailySnapshot(**payload)
            self.db.add(item)
            self.db.flush()
            return item

        for field, value in payload.items():
            setattr(item, field, value)
        self.db.flush()
        return item
