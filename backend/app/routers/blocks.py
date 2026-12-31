"""Apartment blocks router."""
from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_manager
from app.db.session import get_db
from app.models.block import ApartmentBlock
from app.models.complaint import Complaint, ComplaintStatus
from app.models.resident import Resident
from app.models.user import User, UserRole
from app.schemas.block import BlockCreate, BlockOut, BlockUpdate

router = APIRouter(prefix="/api/blocks", tags=["Apartment Blocks"])


def _serialize_block(block: ApartmentBlock, db: Session) -> BlockOut:
    resident_count = db.query(func.count(Resident.id)).filter(Resident.block_id == block.id).scalar() or 0
    complaint_count = db.query(func.count(Complaint.id)).filter(Complaint.block_id == block.id).scalar() or 0
    open_count = (
        db.query(func.count(Complaint.id))
        .filter(
            Complaint.block_id == block.id,
            Complaint.status.notin_([ComplaintStatus.RESOLVED, ComplaintStatus.CLOSED]),
        )
        .scalar()
        or 0
    )
    return BlockOut(
        id=block.id,
        name=block.name,
        code=block.code,
        floors=block.floors,
        total_units=block.total_units,
        description=block.description,
        resident_count=resident_count,
        complaint_count=complaint_count,
        open_complaint_count=open_count,
        created_at=block.created_at,
    )


@router.get("", response_model=List[BlockOut])
def list_blocks(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(ApartmentBlock)
    # Residents only see their assigned block
    if current_user.role == UserRole.RESIDENT and current_user.resident_profile:
        query = query.filter(ApartmentBlock.id == current_user.resident_profile.block_id)
    blocks = query.order_by(ApartmentBlock.code.asc()).all()
    return [_serialize_block(b, db) for b in blocks]


@router.post("", response_model=BlockOut, status_code=status.HTTP_201_CREATED)
def create_block(
    payload: BlockCreate,
    _manager: User = Depends(require_manager),
    db: Session = Depends(get_db),
):
    code = payload.code.strip().upper()
    name = payload.name.strip()
    if db.query(ApartmentBlock).filter((ApartmentBlock.code == code) | (ApartmentBlock.name == name)).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An apartment block with that name or code already exists",
        )
    block = ApartmentBlock(
        name=name,
        code=code,
        floors=payload.floors,
        total_units=payload.total_units,
        description=payload.description,
    )
    db.add(block)
    db.commit()
    db.refresh(block)
    return _serialize_block(block, db)


@router.patch("/{block_id}", response_model=BlockOut)
def update_block(
    block_id: int,
    payload: BlockUpdate,
    _manager: User = Depends(require_manager),
    db: Session = Depends(get_db),
):
    block = db.query(ApartmentBlock).filter(ApartmentBlock.id == block_id).first()
    if not block:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Apartment block not found")
    if payload.name is not None:
        block.name = payload.name.strip()
    if payload.floors is not None:
        block.floors = payload.floors
    if payload.total_units is not None:
        block.total_units = payload.total_units
    if payload.description is not None:
        block.description = payload.description
    db.commit()
    db.refresh(block)
    return _serialize_block(block, db)
