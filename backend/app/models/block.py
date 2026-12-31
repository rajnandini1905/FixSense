"""ApartmentBlock model representing residential towers/wings."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ApartmentBlock(Base):
    __tablename__ = "apartment_blocks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    floors: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    total_units: Mapped[int] = mapped_column(Integer, default=40, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    residents: Mapped[list["Resident"]] = relationship("Resident", back_populates="block")
    complaints: Mapped[list["Complaint"]] = relationship("Complaint", back_populates="block")
