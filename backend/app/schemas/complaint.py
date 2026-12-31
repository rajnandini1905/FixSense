"""Complaint workflow and assignment schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class ComplaintCreate(BaseModel):
    title: str = Field(..., min_length=5, max_length=200)
    description: str = Field(..., min_length=15, max_length=3000)
    auto_assign: bool = True


class ComplaintAssignRequest(BaseModel):
    staff_id: int
    reason: Optional[str] = Field(default=None, max_length=500)


class ComplaintCategoryUpdateRequest(BaseModel):
    final_category: str = Field(..., min_length=2, max_length=60)
    note: Optional[str] = Field(default=None, max_length=500)


class ComplaintStatusUpdateRequest(BaseModel):
    status: str = Field(..., min_length=2, max_length=30)
    note: Optional[str] = Field(default=None, max_length=1000)
    resolution_notes: Optional[str] = Field(default=None, max_length=2000)


class ComplaintReopenRequest(BaseModel):
    reason: str = Field(..., min_length=5, max_length=1000)


class ComplaintDisputeRequest(BaseModel):
    reason: str = Field(..., min_length=5, max_length=1000)


class AssignmentOut(BaseModel):
    id: int
    staff_id: int
    staff_name: str
    employee_code: str
    assignment_type: str
    match_score: Optional[float] = None
    reason: Optional[str] = None
    is_current: bool
    assigned_by_name: Optional[str] = None
    assigned_at: datetime


class StatusHistoryOut(BaseModel):
    id: int
    from_status: Optional[str] = None
    to_status: str
    changed_by_name: Optional[str] = None
    changed_by_role: Optional[str] = None
    note: Optional[str] = None
    created_at: datetime


class StaffRecommendationOut(BaseModel):
    staff_id: int
    full_name: str
    employee_code: str
    primary_category: str
    expertise_categories: List[str]
    is_available: bool
    active_task_count: int
    max_active_tasks: int
    match_score: float
    explanation: str


class ComplaintSummaryOut(BaseModel):
    id: int
    reference_code: str
    title: str
    description: str
    block_id: int
    block_name: str
    block_code: str
    unit_number: str
    resident_id: int
    resident_name: str
    predicted_category: str
    final_category: str
    ml_confidence: float
    ml_model_name: str
    needs_manager_review: bool
    urgency: str
    urgency_reasons: List[str]
    status: str
    assigned_staff_id: Optional[int] = None
    assigned_staff_name: Optional[str] = None
    is_disputed: bool
    reopen_count: int
    is_sla_overdue: bool = False
    days_since_assignment: Optional[float] = None
    created_at: datetime
    updated_at: datetime
    assigned_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None


class ComplaintDetailOut(ComplaintSummaryOut):
    ml_probabilities: Optional[Dict[str, float]] = None
    resolution_notes: Optional[str] = None
    dispute_reason: Optional[str] = None
    started_at: Optional[datetime] = None
    resident_email: str
    resident_phone: Optional[str] = None
    assigned_staff_code: Optional[str] = None
    assignments: List[AssignmentOut] = Field(default_factory=list)
    status_history: List[StatusHistoryOut] = Field(default_factory=list)
    recommendations: List[StaffRecommendationOut] = Field(default_factory=list)
