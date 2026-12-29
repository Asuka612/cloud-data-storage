from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.auth import require_admin
from app.dependencies.pagination import Pagination, get_pagination
from app.models.user import User
from app.schemas.admin_user import (
    AdminAssignPlanRequest,
    AdminResetPasswordRequest,
    AdminUserActiveSubscription,
    AdminUserDetailResponse,
    AdminUserItem,
)
from app.schemas.auth import (
    UpdateUserRoleRequest,
    UpdateUserStatusRequest,
    UserResponse,
)
from app.schemas.common import MessageResponse, Page
from app.services import admin_user_service

# Bộ định tuyến quản lý tài khoản người dùng (đường dẫn gốc: /api/admin/users)
router = APIRouter(prefix="/users", tags=["Admin - Users"])


# Lấy danh sách người dùng (hỗ trợ tìm kiếm theo tên/email, lọc theo vai trò, trạng thái và phân trang)
@router.get("", response_model=Page[AdminUserItem])
def list_users(
    search: str | None = Query(default=None, description="Tìm theo tên hoặc email"),
    role: str | None = Query(default=None, pattern="^(user|admin)$"),
    user_status: str | None = Query(default=None, alias="status", pattern="^(active|locked)$"),
    pagination: Pagination = Depends(get_pagination),
    db: Session = Depends(get_db)
):
    return admin_user_service.list_users(
        db,
        search=search,
        role=role,
        status_filter=user_status,
        pagination=pagination,
    )


# Lấy thông tin chi tiết một người dùng theo mã (kèm dung lượng đã dùng, gói đang hoạt động, thống kê tệp)
@router.get("/{user_id}", response_model=AdminUserDetailResponse)
def get_user_detail(
    user_id: str,
    db: Session = Depends(get_db)
):
    return admin_user_service.get_user_detail(db, user_id)


# Cập nhật trạng thái tài khoản người dùng (active: hoạt động / locked: bị khóa)
@router.patch("/{user_id}/status", response_model=UserResponse)
def update_user_status(
    user_id: str,
    payload: UpdateUserStatusRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    return admin_user_service.update_user_status(
        db, admin=admin, user_id=user_id, new_status=payload.status
    )


# Thay đổi vai trò của người dùng (user: người dùng thường / admin: quản trị viên)
@router.patch("/{user_id}/role", response_model=UserResponse)
def update_user_role(
    user_id: str,
    payload: UpdateUserRoleRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    return admin_user_service.update_user_role(
        db, admin=admin, user_id=user_id, new_role=payload.role
    )


# Đặt lại mật khẩu mới cho người dùng bởi quản trị viên
@router.post("/{user_id}/reset-password", response_model=MessageResponse)
def reset_user_password(
    user_id: str,
    payload: AdminResetPasswordRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    admin_user_service.reset_user_password(
        db, admin=admin, user_id=user_id, new_password=payload.new_password
    )

    return {"message": "Đặt lại mật khẩu thành công"}


# Gán hoặc chuyển đổi gói dịch vụ lưu trữ cho người dùng
@router.patch("/{user_id}/plan", response_model=AdminUserActiveSubscription)
def assign_user_plan(
    user_id: str,
    payload: AdminAssignPlanRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    return admin_user_service.assign_user_plan(
        db, admin=admin, user_id=user_id, plan_id=payload.plan_id
    )
