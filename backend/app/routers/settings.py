from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User
from ..schemas import SettingsSnapshot, SettingsUpdateRequest
from ..security import get_current_user
from ..services.workspace import build_settings_snapshot, ensure_user_preferences

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("", response_model=SettingsSnapshot)
def get_settings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SettingsSnapshot:
    preferences = ensure_user_preferences(db, current_user)
    db.commit()
    db.refresh(preferences)
    return build_settings_snapshot(preferences)


@router.put("", response_model=SettingsSnapshot)
def update_settings(
    payload: SettingsUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SettingsSnapshot:
    preferences = ensure_user_preferences(db, current_user)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(preferences, field, value)
    db.commit()
    db.refresh(preferences)
    return build_settings_snapshot(preferences)
