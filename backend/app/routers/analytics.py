"""Analytics and recurring issue intelligence router."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_manager
from app.db.session import get_db
from app.models.user import User, UserRole
from app.services.analytics import (
    get_manager_analytics,
    get_resident_analytics,
    get_staff_analytics,
)
from app.services.recurring import detect_recurring_issues

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/manager")
def manager_dashboard_analytics(
    _manager: User = Depends(require_manager),
    db: Session = Depends(get_db),
):
    return get_manager_analytics(db)


@router.get("/resident")
def resident_dashboard_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role != UserRole.RESIDENT or not current_user.resident_profile:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Resident access only")
    return get_resident_analytics(db, current_user.resident_profile.id)


@router.get("/staff")
def staff_dashboard_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role != UserRole.STAFF or not current_user.staff_profile:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Staff access only")
    return get_staff_analytics(db, current_user.staff_profile.id)


@router.get("/recurring")
def recurring_complaints(
    window_days: int = Query(default=7, ge=1, le=90),
    similarity_threshold: float = Query(default=0.28, ge=0.05, le=0.95),
    _manager: User = Depends(require_manager),
    db: Session = Depends(get_db),
):
    return detect_recurring_issues(
        db,
        window_days=window_days,
        similarity_threshold=similarity_threshold,
    )
