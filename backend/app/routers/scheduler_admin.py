from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import ScheduledJob, utcnow
from ..security import get_current_user
from ..services.scheduler_service import (
    add_job_to_scheduler,
    get_job_presets,
    get_job_type_metadata,
    get_job_types,
    remove_job_from_scheduler,
    _run_scheduled_job,
)

router = APIRouter(prefix="/api/scheduler-admin", tags=["scheduler-admin"])


class JobCreate(BaseModel):
    name: str = Field(..., max_length=100)
    job_type: str = Field(..., max_length=50)
    cron_expression: str = Field(..., max_length=100)
    is_enabled: bool = True
    description: str | None = Field(default=None, max_length=500)


class JobUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=100)
    cron_expression: str | None = Field(default=None, max_length=100)
    is_enabled: bool | None = None
    description: str | None = Field(default=None, max_length=500)


class JobOut(BaseModel):
    id: str
    name: str
    job_type: str
    cron_expression: str
    is_enabled: bool
    description: str | None
    last_run_at: datetime | None
    last_run_status: str | None
    last_run_message: str | None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


@router.get("/job-types")
def list_job_types(current_user=Depends(get_current_user)) -> dict[str, str]:
    return get_job_types()


@router.get("/job-types/meta")
def list_job_type_meta(current_user=Depends(get_current_user)) -> list[dict[str, str]]:
    return get_job_type_metadata()


@router.get("/job-presets")
def list_job_presets(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> list[dict[str, str | bool | None]]:
    existing_by_type = {
        job.job_type: job
        for job in db.query(ScheduledJob).order_by(ScheduledJob.created_at.desc()).all()
    }
    result: list[dict[str, str | bool | None]] = []
    for preset in get_job_presets():
        existing = existing_by_type.get(str(preset["job_type"]))
        result.append({
            **preset,
            "exists": existing is not None,
            "existing_job_id": existing.id if existing else None,
            "existing_name": existing.name if existing else None,
            "existing_cron_expression": existing.cron_expression if existing else None,
            "existing_enabled": existing.is_enabled if existing else None,
        })
    return result


@router.post("/job-presets/bootstrap")
def bootstrap_job_presets(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict[str, list[str] | int]:
    existing_job_types = {
        job_type
        for (job_type,) in db.query(ScheduledJob.job_type).all()
    }
    created_names: list[str] = []
    skipped_names: list[str] = []

    for preset in get_job_presets():
        job_type = str(preset["job_type"])
        if job_type in existing_job_types:
            skipped_names.append(str(preset["name"]))
            continue

        job = ScheduledJob(
            name=str(preset["name"]),
            job_type=job_type,
            cron_expression=str(preset["cron_expression"]),
            is_enabled=bool(preset["is_enabled"]),
            description=str(preset["description"]),
        )
        db.add(job)
        db.flush()
        if job.is_enabled:
            add_job_to_scheduler(job)
        existing_job_types.add(job_type)
        created_names.append(job.name)

    db.commit()
    return {
        "created": len(created_names),
        "created_names": created_names,
        "skipped_names": skipped_names,
    }


@router.get("/jobs")
def list_jobs(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> list[JobOut]:
    jobs = db.query(ScheduledJob).order_by(ScheduledJob.created_at.desc()).all()
    return [JobOut.model_validate(j) for j in jobs]


@router.post("/jobs")
def create_job(
    payload: JobCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> JobOut:
    job = ScheduledJob(
        name=payload.name,
        job_type=payload.job_type,
        cron_expression=payload.cron_expression,
        is_enabled=payload.is_enabled,
        description=payload.description,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    if job.is_enabled:
        add_job_to_scheduler(job)
    return JobOut.model_validate(job)


@router.get("/jobs/{job_id}")
def get_job(
    job_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> JobOut:
    job = db.get(ScheduledJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="任务不存在")
    return JobOut.model_validate(job)


@router.put("/jobs/{job_id}")
def update_job(
    job_id: str,
    payload: JobUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> JobOut:
    job = db.get(ScheduledJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="任务不存在")

    if payload.name is not None:
        job.name = payload.name
    if payload.cron_expression is not None:
        job.cron_expression = payload.cron_expression
    if payload.is_enabled is not None:
        job.is_enabled = payload.is_enabled
    if payload.description is not None:
        job.description = payload.description

    db.commit()
    db.refresh(job)

    remove_job_from_scheduler(job.id)
    if job.is_enabled:
        add_job_to_scheduler(job)

    return JobOut.model_validate(job)


@router.delete("/jobs/{job_id}")
def delete_job(
    job_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict[str, str]:
    job = db.get(ScheduledJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="任务不存在")
    remove_job_from_scheduler(job.id)
    db.delete(job)
    db.commit()
    return {"message": "删除成功"}


@router.post("/jobs/{job_id}/run")
def run_job_now(
    job_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> dict[str, str]:
    job = db.get(ScheduledJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="任务不存在")

    # 后台线程中立即执行，不阻塞请求
    from ..services.scheduler_service import scheduler

    scheduler.add_job(
        func=_run_scheduled_job,
        args=[job.id, job.job_type],
        id=f"manual_{job.id}_{utcnow().timestamp()}",
        replace_existing=False,
    )
    return {"message": "任务已触发，请在同步日志中查看结果"}


@router.post("/jobs/{job_id}/toggle")
def toggle_job(
    job_id: str,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
) -> JobOut:
    job = db.get(ScheduledJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="任务不存在")

    job.is_enabled = not job.is_enabled
    db.commit()
    db.refresh(job)

    remove_job_from_scheduler(job.id)
    if job.is_enabled:
        add_job_to_scheduler(job)

    return JobOut.model_validate(job)
