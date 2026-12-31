"""Strict complaint lifecycle state machine and validation rules."""
from __future__ import annotations

from fastapi import HTTPException, status

from app.models.complaint import ComplaintStatus
from app.models.user import UserRole


# Allowed transitions: Submitted -> Assigned -> In Progress -> Resolved -> Closed
# Plus: Resident can reopen Resolved/Closed -> Submitted (or Assigned via manager)
# Manager can reassign from Submitted/Assigned/In Progress
ALLOWED_TRANSITIONS: dict[ComplaintStatus, set[ComplaintStatus]] = {
    ComplaintStatus.SUBMITTED: {ComplaintStatus.ASSIGNED},
    ComplaintStatus.ASSIGNED: {ComplaintStatus.IN_PROGRESS, ComplaintStatus.ASSIGNED},
    ComplaintStatus.IN_PROGRESS: {ComplaintStatus.RESOLVED, ComplaintStatus.ASSIGNED},
    ComplaintStatus.RESOLVED: {ComplaintStatus.CLOSED, ComplaintStatus.SUBMITTED},
    ComplaintStatus.CLOSED: {ComplaintStatus.SUBMITTED},
}

ROLE_ALLOWED_TARGET_STATUS: dict[UserRole, set[ComplaintStatus]] = {
    UserRole.MANAGER: {
        ComplaintStatus.SUBMITTED,
        ComplaintStatus.ASSIGNED,
        ComplaintStatus.IN_PROGRESS,
        ComplaintStatus.RESOLVED,
        ComplaintStatus.CLOSED,
    },
    UserRole.STAFF: {
        ComplaintStatus.IN_PROGRESS,
        ComplaintStatus.RESOLVED,
    },
    UserRole.RESIDENT: {
        ComplaintStatus.CLOSED,
        ComplaintStatus.SUBMITTED,  # via reopen endpoint
    },
}


def parse_status(value: str) -> ComplaintStatus:
    normalized = value.strip().lower()
    for member in ComplaintStatus:
        if member.value.lower() == normalized or member.name.lower() == normalized:
            return member
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=f"Invalid complaint status '{value}'. Valid values: {[m.value for m in ComplaintStatus]}",
    )


def validate_transition(
    current_status: ComplaintStatus,
    target_status: ComplaintStatus,
    actor_role: UserRole,
) -> None:
    """Validate that a complaint status transition is legal for both workflow and actor role."""
    if actor_role not in ROLE_ALLOWED_TARGET_STATUS:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Role is not permitted to change complaint status",
        )
    if target_status not in ROLE_ALLOWED_TARGET_STATUS[actor_role]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Role '{actor_role.value}' is not allowed to set status to '{target_status.value}'",
        )
    allowed = ALLOWED_TRANSITIONS.get(current_status, set())
    if target_status not in allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Invalid status transition from '{current_status.value}' "
                f"to '{target_status.value}'."
            ),
        )
