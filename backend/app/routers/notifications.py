from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Notification, Portfolio, User
from ..schemas import NotificationRead
from ..security import get_current_user

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


@router.get("", response_model=list[NotificationRead])
def list_notifications(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[NotificationRead]:
    notifications = db.scalars(
        select(Notification)
        .join(Portfolio, Notification.portfolio_id == Portfolio.id, isouter=True)
        .where((Notification.portfolio_id.is_(None)) | (Portfolio.user_id == current_user.id))
        .order_by(Notification.created_at.desc())
        .limit(20)
    ).all()
    return [NotificationRead.model_validate(item) for item in notifications]


@router.post("/{notification_id}/read", response_model=NotificationRead)
def mark_notification_read(
    notification_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> NotificationRead:
    notification = db.scalars(
        select(Notification)
        .join(Portfolio, Notification.portfolio_id == Portfolio.id, isouter=True)
        .where(Notification.id == notification_id)
        .where((Notification.portfolio_id.is_(None)) | (Portfolio.user_id == current_user.id))
    ).first()
    if not notification:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")
    notification.is_read = True
    db.commit()
    db.refresh(notification)
    return NotificationRead.model_validate(notification)


@router.post("/read-all")
def mark_all_notifications_read(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, int]:
    notifications = db.scalars(
        select(Notification)
        .join(Portfolio, Notification.portfolio_id == Portfolio.id, isouter=True)
        .where((Notification.portfolio_id.is_(None)) | (Portfolio.user_id == current_user.id))
        .where(Notification.is_read.is_(False))
    ).all()
    for item in notifications:
        item.is_read = True
    db.commit()
    return {"updated": len(notifications)}
