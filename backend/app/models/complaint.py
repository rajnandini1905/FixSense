"""Complaint model storing resident maintenance issues, ML predictions, and workflow state."""
from __future__ import annotations

import enum
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Enum, Float, ForeignKey, Index, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ComplaintStatus(str, enum.Enum):
    SUBMITTED = "Submitted"
    ASSIGNED = "Assigned"
    IN_PROGRESS = "In Progress"
    RESOLVED = "Resolved"
    CLOSED = "Closed"


class UrgencyLevel(str, enum.Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


class Complaint(Base):
    __tablename__ = "complaints"
    __table_args__ = (
        Index("ix_complaints_block_created", "block_id", "created_at"),
        Index("ix_complaints_status_urgency", "status", "urgency"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    reference_code: Mapped[str] = mapped_column(String(30), unique=True, index=True, nullable=False)

    resident_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("residents.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    block_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("apartment_blocks.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    unit_number: Mapped[str] = mapped_column(String(30), nullable=False)

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)

    # ML Classification fields
    predicted_category: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    final_category: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    ml_confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    ml_model_name: Mapped[str] = mapped_column(String(80), nullable=False, default="unknown")
    ml_probabilities: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    needs_manager_review: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)

    # Separate rule-based urgency detection
    urgency: Mapped[UrgencyLevel] = mapped_column(
        Enum(UrgencyLevel, name="urgency_level_enum", native_enum=False),
        default=UrgencyLevel.MEDIUM,
        nullable=False,
        index=True,
    )
    urgency_reasons: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)

    # Workflow & lifecycle
    status: Mapped[ComplaintStatus] = mapped_column(
        Enum(ComplaintStatus, name="complaint_status_enum", native_enum=False),
        default=ComplaintStatus.SUBMITTED,
        nullable=False,
        index=True,
    )
    assigned_staff_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("maintenance_staff.id", ondelete="SET NULL"), nullable=True, index=True
    )
    resolution_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    dispute_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_disputed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    reopen_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )
    assigned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    resident: Mapped["Resident"] = relationship("Resident", back_populates="complaints")
    block: Mapped["ApartmentBlock"] = relationship("ApartmentBlock", back_populates="complaints")
    assigned_staff: Mapped["MaintenanceStaff | None"] = relationship(
        "MaintenanceStaff", back_populates="assigned_complaints"
    )
    assignments: Mapped[list["ComplaintAssignment"]] = relationship(
        "ComplaintAssignment",
        back_populates="complaint",
        cascade="all, delete-orphan",
        order_by="ComplaintAssignment.assigned_at.desc()",
    )
    status_history: Mapped[list["ComplaintStatusHistory"]] = relationship(
        "ComplaintStatusHistory",
        back_populates="complaint",
        cascade="all, delete-orphan",
        order_by="ComplaintStatusHistory.created_at.asc()",
    )
