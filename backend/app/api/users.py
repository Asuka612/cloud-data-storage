from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.auth import (
    ChangePasswordRequest,
    UpdateProfileRequest,
    UserResponse
)
from app.services.billing_service import get_current_plan, get_used_storage_bytes
from app.services.user_service import change_password

router = APIRouter(prefix="/api/users", tags=["Users"])


@router.get("/me", response_model=UserResponse)
def get_me(
    current_user: User = Depends(get_current_user)
):
    return current_user


@router.patch("/me", response_model=UserResponse)
def update_me(
    payload: UpdateProfileRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    current_user.username = payload.username.strip()
    db.commit()
    db.refresh(current_user)

    return current_user


@router.post("/me/password")
def update_my_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    change_password(
        db=db,
        user=current_user,
        old_password=payload.old_password,
        new_password=payload.new_password
    )

    return {"message": "Đổi mật khẩu thành công"}


@router.get("/me/quota")
def get_my_quota(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    plan = get_current_plan(db, current_user.user_id)
    quota_bytes = plan.storage_limit_bytes
    used_bytes = get_used_storage_bytes(db, current_user.user_id)

    return {
        "plan_name": plan.name,
        "quota_bytes": quota_bytes,
        "used_bytes": used_bytes,
        "remaining_bytes": max(quota_bytes - used_bytes, 0)
    }
