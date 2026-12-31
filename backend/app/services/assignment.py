"""Intelligent staff assignment scorer and auto-assignment helper."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional, Tuple

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.models.assignment import ComplaintAssignment
from app.models.complaint import Complaint, ComplaintStatus
from app.models.staff import MaintenanceStaff
from app.models.user import User
from app.services.notifications import create_notification

ACTIVE_STATUSES = (ComplaintStatus.ASSIGNED, ComplaintStatus.IN_PROGRESS)


def get_staff_active_counts(db: Session) -> dict[int, int]:
    rows = (
        db.query(Complaint.assigned_staff_id, func.count(Complaint.id))
        .filter(
            Complaint.assigned_staff_id.isnot(None),
            Complaint.status.in_(ACTIVE_STATUSES),
        )
        .group_by(Complaint.assigned_staff_id)
        .all()
    )
    return {staff_id: count for staff_id, count in rows if staff_id is not None}


def rank_staff_for_category(db: Session, category: str, limit: int = 5) -> List[dict]:
    """Score and rank maintenance staff based on category expertise, availability, and workload."""
    staff_members = (
        db.query(MaintenanceStaff)
        .join(User, MaintenanceStaff.user_id == User.id)
        .options(joinedload(MaintenanceStaff.user))
        .filter(User.is_active.is_(True))
        .all()
    )
    active_counts = get_staff_active_counts(db)
    target = category.strip().lower()
    ranked: List[dict] = []

    for member in staff_members:
        expertise_lower = [c.strip().lower() for c in (member.expertise_categories or [])]
        primary_lower = member.primary_category.strip().lower()
        active_count = active_counts.get(member.id, 0)
        max_tasks = max(member.max_active_tasks, 1)

        score = 0.0
        reasons: List[str] = []

        # 1. Expertise match (up to 55 points)
        if primary_lower == target:
            score += 55.0
            reasons.append(f"Primary specialist in {member.primary_category}")
        elif target in expertise_lower:
            score += 38.0
            reasons.append(f"Secondary expertise in {category}")
        else:
            score += 5.0
            reasons.append("General fallback coverage")

        # 2. Availability (up to 25 points)
        if member.is_available:
            score += 25.0
            reasons.append("currently available")
        else:
            reasons.append("marked unavailable")

        # 3. Workload capacity ratio (up to 20 points)
        utilization = active_count / max_tasks
        if active_count < max_tasks:
            capacity_score = round((1.0 - utilization) * 20.0, 2)
            score += capacity_score
            reasons.append(f"{active_count}/{max_tasks} active tasks")
        else:
            score -= 15.0
            reasons.append(f"at capacity ({active_count}/{max_tasks})")

        ranked.append(
            {
                "staff_id": member.id,
                "staff_obj": member,
                "full_name": member.user.full_name,
                "employee_code": member.employee_code,
                "primary_category": member.primary_category,
                "expertise_categories": member.expertise_categories or [member.primary_category],
                "is_available": member.is_available,
                "active_task_count": active_count,
                "max_active_tasks": max_tasks,
                "match_score": round(max(score, 0.0), 1),
                "explanation": "; ".join(reasons),
            }
        )

    ranked.sort(key=lambda x: (-x["match_score"], x["active_task_count"], x["staff_id"]))
    return ranked[:limit]


def assign_complaint_to_staff(
    db: Session,
    complaint: Complaint,
    staff: MaintenanceStaff,
    assigned_by_user_id: Optional[int],
    assignment_type: str = "manual",
    match_score: Optional[float] = None,
    reason: Optional[str] = None,
) -> ComplaintAssignment:
    """Assign (or reassign) a complaint to a maintenance staff member and record history."""
    # Mark previous active assignments as no longer current
    for existing in complaint.assignments:
        if existing.is_current:
            existing.is_current = False

    now = datetime.now(timezone.utc)
    complaint.assigned_staff_id = staff.id
    complaint.assigned_at = now
    if complaint.status in (ComplaintStatus.SUBMITTED, ComplaintStatus.ASSIGNED, ComplaintStatus.IN_PROGRESS):
        complaint.status = ComplaintStatus.ASSIGNED

    record = ComplaintAssignment(
        complaint_id=complaint.id,
        staff_id=staff.id,
        assigned_by_user_id=assigned_by_user_id,
        assignment_type=assignment_type,
        match_score=match_score,
        reason=reason,
        is_current=True,
        assigned_at=now,
    )
    db.add(record)

    # Notify assigned staff
    create_notification(
        db=db,
        user_id=staff.user_id,
        complaint_id=complaint.id,
        notification_type="assignment",
        title=f"New task: {complaint.reference_code}",
        message=(
            f"You have been assigned '{complaint.title}' ({complaint.final_category}, "
            f"{complaint.urgency.value} urgency) in Block {complaint.block.code}, Unit {complaint.unit_number}."
        ),
    )

    return record


def try_auto_assign(
    db: Session,
    complaint: Complaint,
    assigned_by_user_id: Optional[int] = None,
) -> Tuple[Optional[MaintenanceStaff], Optional[dict]]:
    """Automatically assign the best available matching staff member if suitable."""
    ranked = rank_staff_for_category(db, complaint.final_category, limit=5)
    for candidate in ranked:
        if (
            candidate["is_available"]
            and candidate["active_task_count"] < candidate["max_active_tasks"]
            and candidate["match_score"] >= 55.0
        ):
            staff = candidate["staff_obj"]
            assign_complaint_to_staff(
                db=db,
                complaint=complaint,
                staff=staff,
                assigned_by_user_id=assigned_by_user_id,
                assignment_type="auto",
                match_score=candidate["match_score"],
                reason=f"Auto-assigned: {candidate['explanation']}",
            )
            return staff, candidate
    return None, None
