"""MaintenanceStaff profile model storing expertise categories and availability."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class MaintenanceStaff(Base):
    __tablename__ = "maintenance_staff"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    employee_code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    primary_category: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    expertise_categories: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    max_active_tasks: Mapped[int] = mapped_column(Integer, default=6, nullable=False)
    shift_label: Mapped[str] = mapped_column(String(40), default="Day (08:00-17:00)", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    user: Mapped["User"] = relationship("User", back_populates="staff_profile")
    assigned_complaints: Mapped[list["Complaint"]] = relationship(
        "Complaint", back_populates="assigned_staff"
    )
    assignment_records: Mapped[list["ComplaintAssignment"]] = relationship(
        "ComplaintAssignment", back_populates="staff"
    )
