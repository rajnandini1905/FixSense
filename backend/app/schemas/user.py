"""Resident and maintenance staff account management schemas."""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class ResidentCreate(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    full_name: str = Field(..., min_length=2, max_length=150)
    phone: Optional[str] = Field(default=None, max_length=30)
    password: str = Field(..., min_length=8, max_length=128)
    block_id: int
    unit_number: str = Field(..., min_length=1, max_length=30)


class ResidentUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    phone: Optional[str] = Field(default=None, max_length=30)
    block_id: Optional[int] = None
    unit_number: Optional[str] = Field(default=None, min_length=1, max_length=30)
    is_active: Optional[bool] = None


class ResidentOut(BaseModel):
    id: int
    user_id: int
    email: str
    full_name: str
    phone: Optional[str] = None
    is_active: bool
    block_id: int
    block_name: str
    block_code: str
    unit_number: str
    complaint_count: int = 0
    created_at: datetime


class StaffCreate(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    full_name: str = Field(..., min_length=2, max_length=150)
    phone: Optional[str] = Field(default=None, max_length=30)
    password: str = Field(..., min_length=8, max_length=128)
    employee_code: str = Field(..., min_length=2, max_length=30)
    primary_category: str = Field(..., min_length=2, max_length=60)
    expertise_categories: List[str] = Field(default_factory=list)
    max_active_tasks: int = Field(default=6, ge=1, le=50)
    shift_label: str = Field(default="Day (08:00-17:00)", max_length=40)


class StaffUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    phone: Optional[str] = Field(default=None, max_length=30)
    primary_category: Optional[str] = Field(default=None, min_length=2, max_length=60)
    expertise_categories: Optional[List[str]] = None
    is_available: Optional[bool] = None
    max_active_tasks: Optional[int] = Field(default=None, ge=1, le=50)
    shift_label: Optional[str] = Field(default=None, max_length=40)
    is_active: Optional[bool] = None


class StaffOut(BaseModel):
    id: int
    user_id: int
    email: str
    full_name: str
    phone: Optional[str] = None
    is_active: bool
    employee_code: str
    primary_category: str
    expertise_categories: List[str]
    is_available: bool
    max_active_tasks: int
    shift_label: str
    active_task_count: int = 0
    resolved_task_count: int = 0
    created_at: datetime
