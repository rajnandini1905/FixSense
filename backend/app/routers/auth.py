"""Authentication router: login, current user profile, password change."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.deps import get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.db.session import get_db
from app.models.resident import Resident
from app.models.user import User
from app.schemas.auth import ChangePasswordRequest, LoginRequest, TokenResponse, UserSummary

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def build_user_summary(user: User, db: Session) -> UserSummary:
    summary = UserSummary(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        phone=user.phone,
        role=user.role.value,
        is_active=user.is_active,
    )
    if user.resident_profile is not None:
        res = (
            db.query(Resident)
            .options(joinedload(Resident.block))
            .filter(Resident.id == user.resident_profile.id)
            .first()
        )
        if res:
            summary.resident_id = res.id
            summary.block_id = res.block_id
            summary.block_name = res.block.name if res.block else None
            summary.block_code = res.block.code if res.block else None
            summary.unit_number = res.unit_number
    if user.staff_profile is not None:
        st = user.staff_profile
        summary.staff_id = st.id
        summary.employee_code = st.employee_code
        summary.primary_category = st.primary_category
        summary.expertise_categories = st.expertise_categories or [st.primary_category]
        summary.is_available = st.is_available
        summary.shift_label = st.shift_label
    return summary


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = (
        db.query(User)
        .options(joinedload(User.resident_profile), joinedload(User.staff_profile))
        .filter(User.email == email)
        .first()
    )
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated. Contact the apartment manager.",
        )

    token = create_access_token(
        subject=user.id,
        role=user.role.value,
        extra_claims={"email": user.email, "name": user.full_name},
    )
    return TokenResponse(
        access_token=token,
        user=build_user_summary(user, db),
    )


@router.get("/me", response_model=UserSummary)
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return build_user_summary(current_user, db)


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )
    current_user.password_hash = hash_password(payload.new_password)
    db.commit()
    return {"message": "Password updated successfully"}
