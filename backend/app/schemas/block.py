"""Apartment block schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class BlockCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    code: str = Field(..., min_length=1, max_length=20)
    floors: int = Field(default=10, ge=1, le=200)
    total_units: int = Field(default=40, ge=1, le=5000)
    description: Optional[str] = Field(default=None, max_length=500)


class BlockUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    floors: Optional[int] = Field(default=None, ge=1, le=200)
    total_units: Optional[int] = Field(default=None, ge=1, le=5000)
    description: Optional[str] = Field(default=None, max_length=500)


class BlockOut(BaseModel):
    id: int
    name: str
    code: str
    floors: int
    total_units: int
    description: Optional[str] = None
    resident_count: int = 0
    complaint_count: int = 0
    open_complaint_count: int = 0
    created_at: datetime

    model_config = {"from_attributes": True}
