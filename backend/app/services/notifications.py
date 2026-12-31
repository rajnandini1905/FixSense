"""In-app notification helper service."""
from __future__ import annotations

from typing import Optional

from sqlalchemy.orm import Session

from app.models.notification import Notification
from app.models.user import User, UserRole


def create_notification(
    db: Session,
    user_id: int,
    title: str,
    message: str,
    notification_type: str = "status_update",
    complaint_id: Optional[int] = None,
) -> Notification:
    notif = Notification(
        user_id=user_id,
        complaint_id=complaint_id,
        notification_type=notification_type,
        title=title[:160],
        message=message,
        is_read=False,
    )
    db.add(notif)
    return notif


def notify_managers(
    db: Session,
    title: str,
    message: str,
    notification_type: str = "manager_alert",
    complaint_id: Optional[int] = None,
) -> None:
    managers = db.query(User).filter(User.role == UserRole.MANAGER, User.is_active.is_(True)).all()
    for manager in managers:
        create_notification(
            db=db,
            user_id=manager.id,
            title=title,
            message=message,
            notification_type=notification_type,
            complaint_id=complaint_id,
        )
