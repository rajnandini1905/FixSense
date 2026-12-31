"""Complaints router with full RBAC, ML prediction, urgency detection, auto-assignment, and lifecycle audit trail."""
from __future__ import annotations

import secrets
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.deps import get_current_user, require_manager
from app.db.session import get_db
from app.models.assignment import ComplaintAssignment
from app.models.complaint import Complaint, ComplaintStatus, UrgencyLevel
from app.models.resident import Resident
from app.models.staff import MaintenanceStaff
from app.models.status_history import ComplaintStatusHistory
from app.models.user import User, UserRole
from app.schemas.complaint import (
    AssignmentOut,
    ComplaintAssignRequest,
    ComplaintCategoryUpdateRequest,
    ComplaintCreate,
    ComplaintDetailOut,
    ComplaintDisputeRequest,
    ComplaintReopenRequest,
    ComplaintStatusUpdateRequest,
    ComplaintSummaryOut,
    StaffRecommendationOut,
    StatusHistoryOut,
)
from app.services.assignment import (
    assign_complaint_to_staff,
    rank_staff_for_category,
    try_auto_assign,
)
from app.services.ml_inference import ml_service
from app.services.notifications import create_notification, notify_managers
from app.services.urgency import detect_urgency
from app.services.workflow import parse_status, validate_transition

router = APIRouter(prefix="/api/complaints", tags=["Complaints"])


def _generate_reference_code(db: Session) -> str:
    year = datetime.now(timezone.utc).year
    for _ in range(10):
        candidate = f"FX-{year}-{secrets.randbelow(9000) + 1000}"
        if not db.query(Complaint).filter(Complaint.reference_code == candidate).first():
            return candidate
    return f"FX-{year}-{secrets.token_hex(3).upper()}"


def _ensure_aware(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def _sla_info(c: Complaint) -> tuple[bool, Optional[float]]:
    if c.status not in (ComplaintStatus.ASSIGNED, ComplaintStatus.SUBMITTED):
        return False, None
    anchor = _ensure_aware(c.assigned_at or c.created_at)
    if not anchor:
        return False, None
    days = (datetime.now(timezone.utc) - anchor).total_seconds() / 86400.0
    return days >= settings.STAFF_RESPONSE_SLA_DAYS, round(days, 1)


def _serialize_summary(c: Complaint) -> ComplaintSummaryOut:
    overdue, days = _sla_info(c)
    return ComplaintSummaryOut(
        id=c.id,
        reference_code=c.reference_code,
        title=c.title,
        description=c.description,
        block_id=c.block_id,
        block_name=c.block.name if c.block else "",
        block_code=c.block.code if c.block else "",
        unit_number=c.unit_number,
        resident_id=c.resident_id,
        resident_name=c.resident.user.full_name if c.resident and c.resident.user else "",
        predicted_category=c.predicted_category,
        final_category=c.final_category,
        ml_confidence=round(c.ml_confidence, 4),
        ml_model_name=c.ml_model_name,
        needs_manager_review=c.needs_manager_review,
        urgency=c.urgency.value,
        urgency_reasons=c.urgency_reasons or [],
        status=c.status.value,
        assigned_staff_id=c.assigned_staff_id,
        assigned_staff_name=(
            c.assigned_staff.user.full_name
            if c.assigned_staff and c.assigned_staff.user
            else None
        ),
        is_disputed=c.is_disputed,
        reopen_count=c.reopen_count,
        is_sla_overdue=overdue,
        days_since_assignment=days,
        created_at=c.created_at,
        updated_at=c.updated_at,
        assigned_at=c.assigned_at,
        resolved_at=c.resolved_at,
        closed_at=c.closed_at,
    )


def _load_complaint_full(db: Session, complaint_id: int) -> Optional[Complaint]:
    return (
        db.query(Complaint)
        .options(
            joinedload(Complaint.block),
            joinedload(Complaint.resident).joinedload(Resident.user),
            joinedload(Complaint.assigned_staff).joinedload(MaintenanceStaff.user),
            joinedload(Complaint.assignments).joinedload(ComplaintAssignment.staff).joinedload(MaintenanceStaff.user),
            joinedload(Complaint.assignments).joinedload(ComplaintAssignment.assigned_by),
            joinedload(Complaint.status_history).joinedload(ComplaintStatusHistory.changed_by),
        )
        .filter(Complaint.id == complaint_id)
        .first()
    )


def _check_access(complaint: Complaint, current_user: User) -> None:
    if current_user.role == UserRole.MANAGER:
        return
    if current_user.role == UserRole.RESIDENT:
        if not current_user.resident_profile or complaint.resident_id != current_user.resident_profile.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only access your own complaints",
            )
        return
    if current_user.role == UserRole.STAFF:
        if not current_user.staff_profile or complaint.assigned_staff_id != current_user.staff_profile.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only access complaints assigned to you",
            )
        return
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")


def _serialize_detail(c: Complaint, db: Session, include_recommendations: bool = False) -> ComplaintDetailOut:
    summary = _serialize_summary(c)
    recs: List[StaffRecommendationOut] = []
    if include_recommendations:
        ranked = rank_staff_for_category(db, c.final_category, limit=5)
        recs = [
            StaffRecommendationOut(
                staff_id=r["staff_id"],
                full_name=r["full_name"],
                employee_code=r["employee_code"],
                primary_category=r["primary_category"],
                expertise_categories=r["expertise_categories"],
                is_available=r["is_available"],
                active_task_count=r["active_task_count"],
                max_active_tasks=r["max_active_tasks"],
                match_score=r["match_score"],
                explanation=r["explanation"],
            )
            for r in ranked
        ]

    assignments = [
        AssignmentOut(
            id=a.id,
            staff_id=a.staff_id,
            staff_name=a.staff.user.full_name if a.staff and a.staff.user else "Unknown",
            employee_code=a.staff.employee_code if a.staff else "",
            assignment_type=a.assignment_type,
            match_score=a.match_score,
            reason=a.reason,
            is_current=a.is_current,
            assigned_by_name=a.assigned_by.full_name if a.assigned_by else "FixSense AI",
            assigned_at=a.assigned_at,
        )
        for a in c.assignments
    ]

    history = [
        StatusHistoryOut(
            id=h.id,
            from_status=h.from_status,
            to_status=h.to_status,
            changed_by_name=h.changed_by.full_name if h.changed_by else "System",
            changed_by_role=h.changed_by.role.value if h.changed_by else "system",
            note=h.note,
            created_at=h.created_at,
        )
        for h in c.status_history
    ]

    return ComplaintDetailOut(
        **summary.model_dump(),
        ml_probabilities=c.ml_probabilities,
        resolution_notes=c.resolution_notes,
        dispute_reason=c.dispute_reason,
        started_at=c.started_at,
        resident_email=c.resident.user.email if c.resident and c.resident.user else "",
        resident_phone=c.resident.user.phone if c.resident and c.resident.user else None,
        assigned_staff_code=c.assigned_staff.employee_code if c.assigned_staff else None,
        assignments=assignments,
        status_history=history,
        recommendations=recs,
    )


@router.get("", response_model=List[ComplaintSummaryOut])
def list_complaints(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    category: Optional[str] = Query(default=None),
    urgency: Optional[str] = Query(default=None),
    block_id: Optional[int] = Query(default=None),
    needs_review: Optional[bool] = Query(default=None),
    disputed_only: Optional[bool] = Query(default=None),
    overdue_only: Optional[bool] = Query(default=None),
    search: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Complaint).options(
        joinedload(Complaint.block),
        joinedload(Complaint.resident).joinedload(Resident.user),
        joinedload(Complaint.assigned_staff).joinedload(MaintenanceStaff.user),
    )

    # Strict role-based isolation
    if current_user.role == UserRole.RESIDENT:
        if not current_user.resident_profile:
            return []
        query = query.filter(Complaint.resident_id == current_user.resident_profile.id)
    elif current_user.role == UserRole.STAFF:
        if not current_user.staff_profile:
            return []
        query = query.filter(Complaint.assigned_staff_id == current_user.staff_profile.id)

    if status_filter:
        st = parse_status(status_filter)
        query = query.filter(Complaint.status == st)
    if category:
        query = query.filter(Complaint.final_category.ilike(category.strip()))
    if urgency:
        try:
            u = UrgencyLevel(urgency.strip().title())
            query = query.filter(Complaint.urgency == u)
        except ValueError:
            pass
    if block_id is not None and current_user.role == UserRole.MANAGER:
        query = query.filter(Complaint.block_id == block_id)
    if needs_review is not None:
        query = query.filter(Complaint.needs_manager_review.is_(needs_review))
    if disputed_only:
        query = query.filter(Complaint.is_disputed.is_(True))
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Complaint.title.ilike(term),
                Complaint.description.ilike(term),
                Complaint.reference_code.ilike(term),
                Complaint.unit_number.ilike(term),
            )
        )

    complaints = query.order_by(Complaint.created_at.desc()).all()
    if overdue_only:
        complaints = [c for c in complaints if _sla_info(c)[0]]

    return [_serialize_summary(c) for c in complaints]


@router.post("", response_model=ComplaintDetailOut, status_code=status.HTTP_201_CREATED)
def create_complaint(
    payload: ComplaintCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role != UserRole.RESIDENT or not current_user.resident_profile:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only residents can submit maintenance complaints",
        )
    resident = (
        db.query(Resident)
        .options(joinedload(Resident.block), joinedload(Resident.user))
        .filter(Resident.id == current_user.resident_profile.id)
        .first()
    )
    if not resident:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Resident profile missing")

    # 1. Run trained ML category classifier
    try:
        ml_result = ml_service.predict(payload.title, payload.description)
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"ML classification service unavailable: {exc}",
        )

    # 2. Run separate rule-based urgency detector
    urgency_level, urgency_reasons = detect_urgency(payload.title, payload.description)

    complaint = Complaint(
        reference_code=_generate_reference_code(db),
        resident_id=resident.id,
        block_id=resident.block_id,
        unit_number=resident.unit_number,
        title=payload.title.strip(),
        description=payload.description.strip(),
        predicted_category=ml_result["predicted_category"],
        final_category=ml_result["predicted_category"],
        ml_confidence=ml_result["confidence"],
        ml_model_name=ml_result["model_name"],
        ml_probabilities=ml_result["probabilities"],
        needs_manager_review=ml_result["needs_manager_review"],
        urgency=urgency_level,
        urgency_reasons=urgency_reasons,
        status=ComplaintStatus.SUBMITTED,
    )
    db.add(complaint)
    db.flush()

    # Record initial Submitted history
    db.add(
        ComplaintStatusHistory(
            complaint_id=complaint.id,
            from_status=None,
            to_status=ComplaintStatus.SUBMITTED.value,
            changed_by_user_id=current_user.id,
            note=(
                f"Submitted by resident. AI predicted '{ml_result['predicted_category']}' "
                f"({ml_result['confidence']*100:.1f}% confidence via {ml_result['model_name']}). "
                f"Urgency: {urgency_level.value}."
            ),
        )
    )

    # Load relationship needed for notifications/auto-assign
    complaint.block = resident.block

    # 3. Alert manager on low-confidence or Critical/High urgency
    if ml_result["needs_manager_review"]:
        notify_managers(
            db=db,
            complaint_id=complaint.id,
            notification_type="ml_review",
            title=f"Low-confidence ML triage: {complaint.reference_code}",
            message=(
                f"Predicted '{ml_result['predicted_category']}' at "
                f"{ml_result['confidence']*100:.1f}% confidence. Please review category."
            ),
        )
    elif urgency_level in (UrgencyLevel.CRITICAL, UrgencyLevel.HIGH):
        notify_managers(
            db=db,
            complaint_id=complaint.id,
            notification_type="urgent_alert",
            title=f"{urgency_level.value} complaint: {complaint.reference_code}",
            message=f"{complaint.title} in {resident.block.name}, Unit {resident.unit_number}.",
        )

    # 4. Attempt intelligent auto-assignment if confidence is above review threshold
    if payload.auto_assign and not ml_result["needs_manager_review"]:
        assigned_staff, candidate = try_auto_assign(db, complaint, assigned_by_user_id=None)
        if assigned_staff and candidate:
            db.add(
                ComplaintStatusHistory(
                    complaint_id=complaint.id,
                    from_status=ComplaintStatus.SUBMITTED.value,
                    to_status=ComplaintStatus.ASSIGNED.value,
                    changed_by_user_id=None,
                    note=(
                        f"Auto-assigned to {candidate['full_name']} "
                        f"(score {candidate['match_score']}). {candidate['explanation']}"
                    ),
                )
            )
            create_notification(
                db=db,
                user_id=resident.user_id,
                complaint_id=complaint.id,
                notification_type="assignment",
                title=f"Staff assigned to {complaint.reference_code}",
                message=f"{candidate['full_name']} ({candidate['primary_category']}) has been assigned to your complaint.",
            )

    db.commit()
    loaded = _load_complaint_full(db, complaint.id)
    return _serialize_detail(loaded, db, include_recommendations=False)


@router.get("/{complaint_id}", response_model=ComplaintDetailOut)
def get_complaint(
    complaint_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    complaint = _load_complaint_full(db, complaint_id)
    if not complaint:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found")
    _check_access(complaint, current_user)
    return _serialize_detail(
        complaint,
        db,
        include_recommendations=(current_user.role == UserRole.MANAGER),
    )


@router.post("/{complaint_id}/assign", response_model=ComplaintDetailOut)
def assign_complaint(
    complaint_id: int,
    payload: ComplaintAssignRequest,
    manager: User = Depends(require_manager),
    db: Session = Depends(get_db),
):
    complaint = _load_complaint_full(db, complaint_id)
    if not complaint:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found")
    if complaint.status in (ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot assign a complaint that is already resolved or closed",
        )
    staff = (
        db.query(MaintenanceStaff)
        .options(joinedload(MaintenanceStaff.user))
        .filter(MaintenanceStaff.id == payload.staff_id)
        .first()
    )
    if not staff or not staff.user.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Active maintenance staff not found")

    prev_status = complaint.status.value
    assignment_type = "reassign" if complaint.assigned_staff_id is not None else "manual"
    ranked = rank_staff_for_category(db, complaint.final_category, limit=20)
    match_entry = next((r for r in ranked if r["staff_id"] == staff.id), None)
    score = match_entry["match_score"] if match_entry else None

    assign_complaint_to_staff(
        db=db,
        complaint=complaint,
        staff=staff,
        assigned_by_user_id=manager.id,
        assignment_type=assignment_type,
        match_score=score,
        reason=payload.reason or f"Manually {assignment_type}ed by manager {manager.full_name}",
    )

    db.add(
        ComplaintStatusHistory(
            complaint_id=complaint.id,
            from_status=prev_status,
            to_status=ComplaintStatus.ASSIGNED.value,
            changed_by_user_id=manager.id,
            note=f"{'Reassigned' if assignment_type == 'reassign' else 'Assigned'} to {staff.user.full_name}. {payload.reason or ''}".strip(),
        )
    )
    create_notification(
        db=db,
        user_id=complaint.resident.user_id,
        complaint_id=complaint.id,
        notification_type="assignment",
        title=f"Technician updated: {complaint.reference_code}",
        message=f"{staff.user.full_name} is now assigned to handle '{complaint.title}'.",
    )

    db.commit()
    return _serialize_detail(_load_complaint_full(db, complaint.id), db, include_recommendations=True)


@router.patch("/{complaint_id}/category", response_model=ComplaintDetailOut)
def override_category(
    complaint_id: int,
    payload: ComplaintCategoryUpdateRequest,
    manager: User = Depends(require_manager),
    db: Session = Depends(get_db),
):
    complaint = _load_complaint_full(db, complaint_id)
    if not complaint:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found")
    old_cat = complaint.final_category
    complaint.final_category = payload.final_category.strip()
    complaint.needs_manager_review = False
    db.add(
        ComplaintStatusHistory(
            complaint_id=complaint.id,
            from_status=complaint.status.value,
            to_status=complaint.status.value,
            changed_by_user_id=manager.id,
            note=f"Category reviewed by manager: '{old_cat}' -> '{complaint.final_category}'. {payload.note or ''}".strip(),
        )
    )
    db.commit()
    return _serialize_detail(_load_complaint_full(db, complaint.id), db, include_recommendations=True)


@router.patch("/{complaint_id}/status", response_model=ComplaintDetailOut)
def update_status(
    complaint_id: int,
    payload: ComplaintStatusUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    complaint = _load_complaint_full(db, complaint_id)
    if not complaint:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found")
    _check_access(complaint, current_user)

    target = parse_status(payload.status)
    validate_transition(complaint.status, target, current_user.role)

    now = datetime.now(timezone.utc)
    prev = complaint.status.value
    complaint.status = target

    if target == ComplaintStatus.IN_PROGRESS and complaint.started_at is None:
        complaint.started_at = now
    elif target == ComplaintStatus.RESOLVED:
        complaint.resolved_at = now
        if payload.resolution_notes:
            complaint.resolution_notes = payload.resolution_notes.strip()
    elif target == ComplaintStatus.CLOSED:
        complaint.closed_at = now
        complaint.is_disputed = False

    note_text = payload.note or payload.resolution_notes or f"Status updated to {target.value}"
    db.add(
        ComplaintStatusHistory(
            complaint_id=complaint.id,
            from_status=prev,
            to_status=target.value,
            changed_by_user_id=current_user.id,
            note=note_text,
        )
    )

    # Send relevant notifications
    if target == ComplaintStatus.IN_PROGRESS:
        create_notification(
            db=db,
            user_id=complaint.resident.user_id,
            complaint_id=complaint.id,
            notification_type="status_update",
            title=f"Work started: {complaint.reference_code}",
            message=f"{current_user.full_name} has started working on '{complaint.title}'.",
        )
    elif target == ComplaintStatus.RESOLVED:
        create_notification(
            db=db,
            user_id=complaint.resident.user_id,
            complaint_id=complaint.id,
            notification_type="resolved",
            title=f"Complaint resolved: {complaint.reference_code}",
            message=(
                f"'{complaint.title}' has been marked Resolved. "
                "Please confirm and close it, or reopen if the issue persists."
            ),
        )
        notify_managers(
            db=db,
            complaint_id=complaint.id,
            notification_type="resolved",
            title=f"Resolved: {complaint.reference_code}",
            message=f"{current_user.full_name} marked '{complaint.title}' as Resolved.",
        )
    elif target == ComplaintStatus.CLOSED:
        if complaint.assigned_staff:
            create_notification(
                db=db,
                user_id=complaint.assigned_staff.user_id,
                complaint_id=complaint.id,
                notification_type="closed",
                title=f"Closed by resident: {complaint.reference_code}",
                message=f"Resident confirmed resolution for '{complaint.title}'.",
            )

    db.commit()
    return _serialize_detail(
        _load_complaint_full(db, complaint.id),
        db,
        include_recommendations=(current_user.role == UserRole.MANAGER),
    )


@router.post("/{complaint_id}/reopen", response_model=ComplaintDetailOut)
def reopen_complaint(
    complaint_id: int,
    payload: ComplaintReopenRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    complaint = _load_complaint_full(db, complaint_id)
    if not complaint:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found")
    if current_user.role not in (UserRole.RESIDENT, UserRole.MANAGER):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only residents or managers can reopen complaints")
    _check_access(complaint, current_user)
    if complaint.status not in (ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only Resolved or Closed complaints can be reopened",
        )

    prev = complaint.status.value
    complaint.status = ComplaintStatus.SUBMITTED
    complaint.reopen_count += 1
    complaint.resolved_at = None
    complaint.closed_at = None
    complaint.is_disputed = True
    complaint.dispute_reason = payload.reason.strip()

    db.add(
        ComplaintStatusHistory(
            complaint_id=complaint.id,
            from_status=prev,
            to_status=ComplaintStatus.SUBMITTED.value,
            changed_by_user_id=current_user.id,
            note=f"Complaint reopened: {payload.reason.strip()}",
        )
    )
    notify_managers(
        db=db,
        complaint_id=complaint.id,
        notification_type="reopened",
        title=f"Reopened: {complaint.reference_code}",
        message=f"Resident reopened '{complaint.title}': {payload.reason.strip()}",
    )
    if complaint.assigned_staff:
        create_notification(
            db=db,
            user_id=complaint.assigned_staff.user_id,
            complaint_id=complaint.id,
            notification_type="reopened",
            title=f"Task reopened: {complaint.reference_code}",
            message=f"'{complaint.title}' was reopened by the resident.",
        )

    db.commit()
    return _serialize_detail(
        _load_complaint_full(db, complaint.id),
        db,
        include_recommendations=(current_user.role == UserRole.MANAGER),
    )


@router.post("/{complaint_id}/dispute", response_model=ComplaintDetailOut)
def dispute_complaint(
    complaint_id: int,
    payload: ComplaintDisputeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    complaint = _load_complaint_full(db, complaint_id)
    if not complaint:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found")
    _check_access(complaint, current_user)
    complaint.is_disputed = True
    complaint.dispute_reason = payload.reason.strip()
    db.add(
        ComplaintStatusHistory(
            complaint_id=complaint.id,
            from_status=complaint.status.value,
            to_status=complaint.status.value,
            changed_by_user_id=current_user.id,
            note=f"Dispute raised: {payload.reason.strip()}",
        )
    )
    notify_managers(
        db=db,
        complaint_id=complaint.id,
        notification_type="dispute",
        title=f"Disputed complaint: {complaint.reference_code}",
        message=f"Dispute raised on '{complaint.title}': {payload.reason.strip()}",
    )
    db.commit()
    return _serialize_detail(
        _load_complaint_full(db, complaint.id),
        db,
        include_recommendations=(current_user.role == UserRole.MANAGER),
    )


@router.post("/{complaint_id}/resolve-dispute", response_model=ComplaintDetailOut)
def resolve_dispute(
    complaint_id: int,
    note: str = Query(default="Dispute reviewed and resolved by manager."),
    manager: User = Depends(require_manager),
    db: Session = Depends(get_db),
):
    complaint = _load_complaint_full(db, complaint_id)
    if not complaint:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found")
    complaint.is_disputed = False
    db.add(
        ComplaintStatusHistory(
            complaint_id=complaint.id,
            from_status=complaint.status.value,
            to_status=complaint.status.value,
            changed_by_user_id=manager.id,
            note=f"Dispute cleared: {note}",
        )
    )
    db.commit()
    return _serialize_detail(_load_complaint_full(db, complaint.id), db, include_recommendations=True)
