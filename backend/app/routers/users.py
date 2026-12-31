"""Manager-only user management router for Residents and Maintenance Staff."""
from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.core.deps import require_manager
from app.core.security import hash_password
from app.db.session import get_db
from app.models.block import ApartmentBlock
from app.models.complaint import Complaint, ComplaintStatus
from app.models.resident import Resident
from app.models.staff import MaintenanceStaff
from app.models.user import User, UserRole
from app.schemas.user import ResidentCreate, ResidentOut, ResidentUpdate, StaffCreate, StaffOut, StaffUpdate

router = APIRouter(prefix="/api/users", tags=["User Management"])


def _serialize_resident(r: Resident, db: Session) -> ResidentOut:
    count = db.query(func.count(Complaint.id)).filter(Complaint.resident_id == r.id).scalar() or 0
    return ResidentOut(
        id=r.id,
        user_id=r.user_id,
        email=r.user.email,
        full_name=r.user.full_name,
        phone=r.user.phone,
        is_active=r.user.is_active,
        block_id=r.block_id,
        block_name=r.block.name,
        block_code=r.block.code,
        unit_number=r.unit_number,
        complaint_count=count,
        created_at=r.created_at,
    )


def _serialize_staff(s: MaintenanceStaff, db: Session) -> StaffOut:
    active = (
        db.query(func.count(Complaint.id))
        .filter(
            Complaint.assigned_staff_id == s.id,
            Complaint.status.in_([ComplaintStatus.ASSIGNED, ComplaintStatus.IN_PROGRESS]),
        )
        .scalar()
        or 0
    )
    resolved = (
        db.query(func.count(Complaint.id))
        .filter(
            Complaint.assigned_staff_id == s.id,
            Complaint.status.in_([ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED]),
        )
        .scalar()
        or 0
    )
    return StaffOut(
        id=s.id,
        user_id=s.user_id,
        email=s.user.email,
        full_name=s.user.full_name,
        phone=s.user.phone,
        is_active=s.user.is_active,
        employee_code=s.employee_code,
        primary_category=s.primary_category,
        expertise_categories=s.expertise_categories or [s.primary_category],
        is_available=s.is_available,
        max_active_tasks=s.max_active_tasks,
        shift_label=s.shift_label,
        active_task_count=active,
        resolved_task_count=resolved,
        created_at=s.created_at,
    )


@router.get("/residents", response_model=List[ResidentOut])
def list_residents(
    _manager: User = Depends(require_manager),
    db: Session = Depends(get_db),
):
    residents = (
        db.query(Resident)
        .options(joinedload(Resident.user), joinedload(Resident.block))
        .order_by(Resident.created_at.desc())
        .all()
    )
    return [_serialize_resident(r, db) for r in residents]


@router.post("/residents", response_model=ResidentOut, status_code=status.HTTP_201_CREATED)
def create_resident(
    payload: ResidentCreate,
    _manager: User = Depends(require_manager),
    db: Session = Depends(get_db),
):
    email = payload.email.strip().lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered")
    block = db.query(ApartmentBlock).filter(ApartmentBlock.id == payload.block_id).first()
    if not block:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Apartment block not found")
    unit = payload.unit_number.strip().upper()
    if (
        db.query(Resident)
        .filter(Resident.block_id == block.id, Resident.unit_number == unit)
        .first()
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Unit {unit} in {block.name} is already assigned to a resident",
        )

    user = User(
        email=email,
        full_name=payload.full_name.strip(),
        phone=payload.phone,
        password_hash=hash_password(payload.password),
        role=UserRole.RESIDENT,
        is_active=True,
    )
    db.add(user)
    db.flush()

    resident = Resident(user_id=user.id, block_id=block.id, unit_number=unit)
    db.add(resident)
    db.commit()
    db.refresh(resident)
    resident = (
        db.query(Resident)
        .options(joinedload(Resident.user), joinedload(Resident.block))
        .filter(Resident.id == resident.id)
        .first()
    )
    return _serialize_resident(resident, db)


@router.patch("/residents/{resident_id}", response_model=ResidentOut)
def update_resident(
    resident_id: int,
    payload: ResidentUpdate,
    _manager: User = Depends(require_manager),
    db: Session = Depends(get_db),
):
    resident = (
        db.query(Resident)
        .options(joinedload(Resident.user), joinedload(Resident.block))
        .filter(Resident.id == resident_id)
        .first()
    )
    if not resident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resident not found")
    if payload.full_name is not None:
        resident.user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        resident.user.phone = payload.phone
    if payload.is_active is not None:
        resident.user.is_active = payload.is_active
    if payload.block_id is not None:
        if not db.query(ApartmentBlock).filter(ApartmentBlock.id == payload.block_id).first():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Block not found")
        resident.block_id = payload.block_id
    if payload.unit_number is not None:
        resident.unit_number = payload.unit_number.strip().upper()
    db.commit()
    db.refresh(resident)
    return _serialize_resident(resident, db)


@router.get("/staff", response_model=List[StaffOut])
def list_staff(
    _manager: User = Depends(require_manager),
    db: Session = Depends(get_db),
):
    members = (
        db.query(MaintenanceStaff)
        .options(joinedload(MaintenanceStaff.user))
        .order_by(MaintenanceStaff.created_at.desc())
        .all()
    )
    return [_serialize_staff(s, db) for s in members]


@router.post("/staff", response_model=StaffOut, status_code=status.HTTP_201_CREATED)
def create_staff(
    payload: StaffCreate,
    _manager: User = Depends(require_manager),
    db: Session = Depends(get_db),
):
    email = payload.email.strip().lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered")
    code = payload.employee_code.strip().upper()
    if db.query(MaintenanceStaff).filter(MaintenanceStaff.employee_code == code).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Employee code already exists")

    user = User(
        email=email,
        full_name=payload.full_name.strip(),
        phone=payload.phone,
        password_hash=hash_password(payload.password),
        role=UserRole.STAFF,
        is_active=True,
    )
    db.add(user)
    db.flush()

    expertise = list(dict.fromkeys([payload.primary_category.strip()] + [c.strip() for c in payload.expertise_categories if c.strip()]))
    staff = MaintenanceStaff(
        user_id=user.id,
        employee_code=code,
        primary_category=payload.primary_category.strip(),
        expertise_categories=expertise,
        is_available=True,
        max_active_tasks=payload.max_active_tasks,
        shift_label=payload.shift_label,
    )
    db.add(staff)
    db.commit()
    staff = (
        db.query(MaintenanceStaff)
        .options(joinedload(MaintenanceStaff.user))
        .filter(MaintenanceStaff.id == staff.id)
        .first()
    )
    return _serialize_staff(staff, db)


@router.patch("/staff/{staff_id}", response_model=StaffOut)
def update_staff(
    staff_id: int,
    payload: StaffUpdate,
    _manager: User = Depends(require_manager),
    db: Session = Depends(get_db),
):
    staff = (
        db.query(MaintenanceStaff)
        .options(joinedload(MaintenanceStaff.user))
        .filter(MaintenanceStaff.id == staff_id)
        .first()
    )
    if not staff:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Staff member not found")
    if payload.full_name is not None:
        staff.user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        staff.user.phone = payload.phone
    if payload.is_active is not None:
        staff.user.is_active = payload.is_active
    if payload.primary_category is not None:
        staff.primary_category = payload.primary_category.strip()
    if payload.expertise_categories is not None:
        staff.expertise_categories = payload.expertise_categories
    if payload.is_available is not None:
        staff.is_available = payload.is_available
    if payload.max_active_tasks is not None:
        staff.max_active_tasks = payload.max_active_tasks
    if payload.shift_label is not None:
        staff.shift_label = payload.shift_label
    db.commit()
    db.refresh(staff)
    return _serialize_staff(staff, db)
