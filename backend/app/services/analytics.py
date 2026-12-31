"""Database-backed analytics service for Manager, Resident, and Staff dashboards."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.models.block import ApartmentBlock
from app.models.complaint import Complaint, ComplaintStatus, UrgencyLevel
from app.models.staff import MaintenanceStaff
from app.models.user import User
from app.services.recurring import detect_recurring_issues


def _is_sla_overdue(c: Complaint, now: datetime) -> bool:
    if c.status not in (ComplaintStatus.ASSIGNED, ComplaintStatus.SUBMITTED):
        return False
    anchor = c.assigned_at or c.created_at
    if anchor.tzinfo is None:
        anchor = anchor.replace(tzinfo=timezone.utc)
    return (now - anchor).total_seconds() >= settings.STAFF_RESPONSE_SLA_DAYS * 86400


def get_manager_analytics(db: Session) -> dict:
    now = datetime.now(timezone.utc)
    complaints = (
        db.query(Complaint)
        .options(joinedload(Complaint.block), joinedload(Complaint.assigned_staff))
        .all()
    )
    blocks = db.query(ApartmentBlock).all()
    staff_members = (
        db.query(MaintenanceStaff)
        .join(User, MaintenanceStaff.user_id == User.id)
        .options(joinedload(MaintenanceStaff.user))
        .filter(User.is_active.is_(True))
        .all()
    )

    total = len(complaints)
    pending = sum(1 for c in complaints if c.status in (ComplaintStatus.SUBMITTED, ComplaintStatus.ASSIGNED))
    in_progress = sum(1 for c in complaints if c.status == ComplaintStatus.IN_PROGRESS)
    resolved = sum(1 for c in complaints if c.status in (ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED))
    urgent = sum(
        1
        for c in complaints
        if c.urgency in (UrgencyLevel.HIGH, UrgencyLevel.CRITICAL)
        and c.status not in (ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED)
    )
    needs_review = sum(1 for c in complaints if c.needs_manager_review and c.status != ComplaintStatus.CLOSED)
    disputed = sum(1 for c in complaints if c.is_disputed and c.status != ComplaintStatus.CLOSED)
    sla_overdue = sum(1 for c in complaints if _is_sla_overdue(c, now))

    # Category distribution
    cat_counts: dict[str, int] = defaultdict(int)
    for c in complaints:
        cat_counts[c.final_category] += 1
    by_category = [
        {"category": k, "count": v}
        for k, v in sorted(cat_counts.items(), key=lambda kv: -kv[1])
    ]

    # Block distribution
    block_counts: dict[int, dict] = {
        b.id: {"block_id": b.id, "block_name": b.name, "block_code": b.code, "total": 0, "open": 0, "resolved": 0}
        for b in blocks
    }
    for c in complaints:
        entry = block_counts.get(c.block_id)
        if entry:
            entry["total"] += 1
            if c.status in (ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED):
                entry["resolved"] += 1
            else:
                entry["open"] += 1
    by_block = sorted(block_counts.values(), key=lambda x: -x["total"])

    # Status distribution
    status_counts: dict[str, int] = {s.value: 0 for s in ComplaintStatus}
    for c in complaints:
        status_counts[c.status.value] += 1
    by_status = [{"status": k, "count": v} for k, v in status_counts.items()]

    # Urgency distribution
    urgency_counts: dict[str, int] = {u.value: 0 for u in UrgencyLevel}
    for c in complaints:
        urgency_counts[c.urgency.value] += 1
    by_urgency = [{"urgency": k, "count": v} for k, v in urgency_counts.items()]

    # 14-day resolution & submission trend
    days = 14
    trend_map = {}
    for offset in range(days - 1, -1, -1):
        d = (now - timedelta(days=offset)).date()
        trend_map[d.isoformat()] = {"date": d.isoformat(), "label": d.strftime("%b %d"), "submitted": 0, "resolved": 0}

    for c in complaints:
        c_date = c.created_at.date().isoformat()
        if c_date in trend_map:
            trend_map[c_date]["submitted"] += 1
        if c.resolved_at:
            r_date = c.resolved_at.date().isoformat()
            if r_date in trend_map:
                trend_map[r_date]["resolved"] += 1
    trends = list(trend_map.values())

    # Staff workload & performance
    staff_workload = []
    for s in staff_members:
        assigned = [c for c in complaints if c.assigned_staff_id == s.id]
        active = sum(1 for c in assigned if c.status in (ComplaintStatus.ASSIGNED, ComplaintStatus.IN_PROGRESS))
        done = sum(1 for c in assigned if c.status in (ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED))
        resolution_hours = []
        for c in assigned:
            if c.resolved_at and c.created_at:
                ca = c.created_at if c.created_at.tzinfo else c.created_at.replace(tzinfo=timezone.utc)
                ra = c.resolved_at if c.resolved_at.tzinfo else c.resolved_at.replace(tzinfo=timezone.utc)
                resolution_hours.append((ra - ca).total_seconds() / 3600.0)
        avg_hours = round(sum(resolution_hours) / len(resolution_hours), 1) if resolution_hours else None
        staff_workload.append(
            {
                "staff_id": s.id,
                "full_name": s.user.full_name,
                "employee_code": s.employee_code,
                "primary_category": s.primary_category,
                "is_available": s.is_available,
                "active_tasks": active,
                "max_active_tasks": s.max_active_tasks,
                "resolved_tasks": done,
                "avg_resolution_hours": avg_hours,
            }
        )

    recurring = detect_recurring_issues(db)

    # Average ML confidence
    avg_confidence = (
        round(sum(c.ml_confidence for c in complaints) / total, 3) if total else 0.0
    )

    return {
        "kpis": {
            "total_complaints": total,
            "pending_complaints": pending,
            "in_progress_complaints": in_progress,
            "resolved_complaints": resolved,
            "urgent_complaints": urgent,
            "needs_review": needs_review,
            "disputed_complaints": disputed,
            "sla_overdue": sla_overdue,
            "recurring_clusters": recurring["total_clusters"],
            "avg_ml_confidence": avg_confidence,
        },
        "by_category": by_category,
        "by_block": by_block,
        "by_status": by_status,
        "by_urgency": by_urgency,
        "trends": trends,
        "staff_workload": staff_workload,
        "recurring_alerts": recurring["clusters"][:5],
    }


def get_resident_analytics(db: Session, resident_id: int) -> dict:
    complaints = (
        db.query(Complaint)
        .filter(Complaint.resident_id == resident_id)
        .order_by(Complaint.updated_at.desc())
        .all()
    )
    total = len(complaints)
    pending = sum(
        1 for c in complaints if c.status in (ComplaintStatus.SUBMITTED, ComplaintStatus.ASSIGNED, ComplaintStatus.IN_PROGRESS)
    )
    resolved = sum(1 for c in complaints if c.status in (ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED))
    awaiting_closure = sum(1 for c in complaints if c.status == ComplaintStatus.RESOLVED)
    reopened = sum(1 for c in complaints if c.reopen_count > 0)

    return {
        "kpis": {
            "total_submitted": total,
            "pending": pending,
            "resolved": resolved,
            "awaiting_closure": awaiting_closure,
            "reopened": reopened,
        }
    }


def get_staff_analytics(db: Session, staff_id: int) -> dict:
    complaints = (
        db.query(Complaint)
        .filter(Complaint.assigned_staff_id == staff_id)
        .order_by(Complaint.updated_at.desc())
        .all()
    )
    assigned_total = len(complaints)
    pending = sum(1 for c in complaints if c.status == ComplaintStatus.ASSIGNED)
    in_progress = sum(1 for c in complaints if c.status == ComplaintStatus.IN_PROGRESS)
    completed = sum(1 for c in complaints if c.status in (ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED))
    urgent = sum(
        1
        for c in complaints
        if c.urgency in (UrgencyLevel.HIGH, UrgencyLevel.CRITICAL)
        and c.status in (ComplaintStatus.ASSIGNED, ComplaintStatus.IN_PROGRESS)
    )

    return {
        "kpis": {
            "total_assigned": assigned_total,
            "pending_tasks": pending,
            "in_progress_tasks": in_progress,
            "completed_tasks": completed,
            "urgent_tasks": urgent,
        }
    }
