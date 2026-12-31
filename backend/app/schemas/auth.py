"""Authentication schemas."""
from __future__ import annotations

from typing import List, Optional
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=4, max_length=128)


class UserSummary(BaseModel):
    id: int
    email: str
    full_name: str
    phone: Optional[str] = None
    role: str
    is_active: bool
    # Role-specific profile summaries (never expose password_hash)
    resident_id: Optional[int] = None
    block_id: Optional[int] = None
    block_name: Optional[str] = None
    block_code: Optional[str] = None
    unit_number: Optional[str] = None
    staff_id: Optional[int] = None
    employee_code: Optional[str] = None
    primary_category: Optional[str] = None
    expertise_categories: Optional[List[str]] = None
    is_available: Optional[bool] = None
    shift_label: Optional[str] = None

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserSummary


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=4, max_length=128)
    new_password: str = Field(..., min_length=8, max_length=128)
