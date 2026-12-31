"""Resident profile model linked 1-to-1 with User and assigned to an ApartmentBlock."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Resident(Base):
    __tablename__ = "residents"
    __table_args__ = (
        UniqueConstraint("block_id", "unit_number", name="uq_resident_block_unit"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    block_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("apartment_blocks.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    unit_number: Mapped[str] = mapped_column(String(30), nullable=False)
    move_in_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    user: Mapped["User"] = relationship("User", back_populates="resident_profile")
    block: Mapped["ApartmentBlock"] = relationship("ApartmentBlock", back_populates="residents")
    complaints: Mapped[list["Complaint"]] = relationship("Complaint", back_populates="resident")
