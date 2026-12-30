from fastapi import HTTPException, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.core.config import DEFAULT_STORAGE_QUOTA_BYTES
from app.core.security import hash_password
from app.dependencies.pagination import Pagination
from app.models.billing import Subscription
from app.models.file import File as FileModel
from app.models.billing import Plan
from app.models.user import User
from app.schemas.admin_user import (
    AdminUserActiveSubscription,
    AdminUserDetailResponse,
    AdminUserFileItem,
    AdminUserItem,
)
from app.schemas.common import Page
from app.services.audit_service import record_audit_log
from app.services.storage_service import (
    active_subscription_filter,
    assign_plan_to_user,
    cancel_pending_orders,
    format_bytes,
    get_user_active_subscription,
    get_user_quota_bytes,
    get_user_used_bytes,
)

# Số lượng tệp tải lên gần nhất hiển thị trong trang chi tiết người dùng
RECENT_FILES_LIMIT = 10


# -----------------------------------------------------
# Các hàm hỗ trợ (Helpers)
# -----------------------------------------------------

# Tìm người dùng theo mã ID; nếu không tồn tại thì báo lỗi 404
def get_user_or_404(db: Session, user_id: str) -> User:
    user = db.get(User, user_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy người dùng"
        )

    return user


# Đếm số quản trị viên đang hoạt động trong hệ thống
def count_active_admins(db: Session) -> int:
    return int(
        db.query(func.count(User.user_id))
        .filter(User.role == "admin", User.status == "active")
        .scalar() or 0
    )


# Kiểm tra người dùng này có phải là quản trị viên hoạt động cuối cùng hay không
def _is_last_active_admin(db: Session, user: User) -> bool:
    return (
        user.role == "admin"
        and user.status == "active"
        and count_active_admins(db) <= 1
    )


def _file_stats_by_user(db: Session, user_ids: list[str]) -> dict[str, tuple[int, int]]:
    """Trả về {user_id: (số file, tổng byte)} cho các file chưa bị xóa."""
    rows = (
        db.query(
            FileModel.user_id,
            func.count(FileModel.file_id),
            func.coalesce(func.sum(FileModel.size_bytes), 0),
        )
        .filter(FileModel.user_id.in_(user_ids), FileModel.deleted_at.is_(None))
        .group_by(FileModel.user_id)
        .all()
    )

    return {uid: (int(count or 0), int(used or 0)) for uid, count, used in rows}


def _active_plan_by_user(db: Session, user_ids: list[str]) -> dict[str, tuple[str, int]]:
    """Trả về {user_id: (tên gói, hạn mức)} theo gói đang hoạt động mới nhất."""
    rows = (
        db.query(Subscription.user_id, Plan.name, Subscription.storage_limit_bytes)
        .join(Plan, Subscription.plan_id == Plan.plan_id)
        .filter(Subscription.user_id.in_(user_ids), active_subscription_filter())
        .order_by(Subscription.start_date.desc())
        .all()
    )

    result: dict[str, tuple[str, int]] = {}

    for uid, plan_name, quota in rows:
        result.setdefault(uid, (plan_name, int(quota)))

    return result


# -----------------------------------------------------
# Các hàm truy vấn dữ liệu (Queries)
# -----------------------------------------------------

# Lấy danh sách người dùng có lọc (tìm kiếm tên/email, vai trò, trạng thái) và phân trang
def list_users(
    db: Session,
    *,
    search: str | None,
    role: str | None,
    status_filter: str | None,
    pagination: Pagination
) -> Page[AdminUserItem]:
    query = db.query(User)

    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(or_(User.username.ilike(pattern), User.email.ilike(pattern)))

    if role:
        query = query.filter(User.role == role)

    if status_filter:
        query = query.filter(User.status == status_filter)

    total = query.count()
    users = (
        query.order_by(User.created_at.desc())
        .offset(pagination.skip)
        .limit(pagination.limit)
        .all()
    )

    user_ids = [u.user_id for u in users]
    file_stats = _file_stats_by_user(db, user_ids) if user_ids else {}
    active_plans = _active_plan_by_user(db, user_ids) if user_ids else {}

    items = []

    for user in users:
        file_count, used_bytes = file_stats.get(user.user_id, (0, 0))
        plan_name, quota_bytes = active_plans.get(
            user.user_id, (None, DEFAULT_STORAGE_QUOTA_BYTES)
        )

        items.append(AdminUserItem(
            user_id=user.user_id,
            username=user.username,
            email=user.email,
            role=user.role,
            status=user.status,
            created_at=user.created_at,
            updated_at=user.updated_at,
            file_count=file_count,
            used_bytes=used_bytes,
            quota_bytes=quota_bytes,
            active_plan_name=plan_name,
        ))

    return Page[AdminUserItem](
        total=total,
        skip=pagination.skip,
        limit=pagination.limit,
        items=items,
    )


# Lấy thông tin chi tiết một người dùng: dung lượng đã dùng/còn lại, gói đang dùng và 10 tệp gần nhất
def get_user_detail(db: Session, user_id: str) -> AdminUserDetailResponse:
    user = get_user_or_404(db, user_id)

    used_bytes = get_user_used_bytes(db, user.user_id)
    quota_bytes = get_user_quota_bytes(db, user.user_id)
    remaining_bytes = max(quota_bytes - used_bytes, 0)
    usage_percentage = round(used_bytes / quota_bytes * 100, 2) if quota_bytes > 0 else 0.0

    active_files = db.query(FileModel).filter(
        FileModel.user_id == user.user_id,
        FileModel.deleted_at.is_(None),
    )

    file_count = active_files.count()
    recent_files = (
        active_files.order_by(FileModel.uploaded_at.desc())
        .limit(RECENT_FILES_LIMIT)
        .all()
    )

    active_subscription = None
    active = get_user_active_subscription(db, user.user_id)

    if active is not None:
        subscription, plan = active
        active_subscription = AdminUserActiveSubscription(
            subscription_id=subscription.subscription_id,
            plan_id=plan.plan_id,
            plan_name=plan.name,
            storage_quota_bytes=subscription.storage_limit_bytes,
            status=subscription.status,
            start_at=subscription.start_date,
            end_at=subscription.end_date,
        )

    return AdminUserDetailResponse(
        user_id=user.user_id,
        username=user.username,
        email=user.email,
        role=user.role,
        status=user.status,
        created_at=user.created_at,
        updated_at=user.updated_at,
        file_count=file_count,
        used_bytes=used_bytes,
        used_formatted=format_bytes(used_bytes),
        quota_bytes=quota_bytes,
        quota_formatted=format_bytes(quota_bytes),
        remaining_bytes=remaining_bytes,
        remaining_formatted=format_bytes(remaining_bytes),
        usage_percentage=usage_percentage,
        active_subscription=active_subscription,
        recent_files=[AdminUserFileItem.model_validate(f) for f in recent_files],
    )


# -----------------------------------------------------
# Các hàm thay đổi dữ liệu (Commands)
# -----------------------------------------------------

# Khóa hoặc mở khóa tài khoản người dùng (chặn tự khóa mình hoặc khóa quản trị viên cuối cùng)
def update_user_status(db: Session, *, admin: User, user_id: str, new_status: str) -> User:
    user = get_user_or_404(db, user_id)

    if new_status == "locked":
        if user.user_id == admin.user_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Bạn không thể tự khóa tài khoản của chính mình."
            )

        if _is_last_active_admin(db, user):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Không thể khóa tài khoản này vì đây là quản trị viên hoạt động cuối cùng của hệ thống."
            )

    previous_status = user.status
    user.status = new_status

    record_audit_log(
        db,
        actor_id=admin.user_id,
        action="admin.user.status_updated",
        resource_type="user",
        resource_id=user.user_id,
        detail={"from": previous_status, "to": new_status, "email": user.email},
    )

    db.commit()
    db.refresh(user)

    return user


# Thay đổi vai trò người dùng giữa user và admin (chặn tự hạ quyền hoặc hạ quyền quản trị viên cuối cùng)
def update_user_role(db: Session, *, admin: User, user_id: str, new_role: str) -> User:
    user = get_user_or_404(db, user_id)

    if new_role != "admin":
        if user.user_id == admin.user_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Bạn không thể tự hạ quyền quản trị của chính mình."
            )

        if _is_last_active_admin(db, user):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Không thể hạ quyền tài khoản này vì đây là quản trị viên hoạt động cuối cùng của hệ thống."
            )

    previous_role = user.role
    user.role = new_role

    record_audit_log(
        db,
        actor_id=admin.user_id,
        action="admin.user.role_updated",
        resource_type="user",
        resource_id=user.user_id,
        detail={"from": previous_role, "to": new_role, "email": user.email},
    )

    db.commit()
    db.refresh(user)

    return user


# Đặt lại mật khẩu mới (đã băm bảo mật) cho người dùng và ghi nhật ký thao tác
def reset_user_password(db: Session, *, admin: User, user_id: str, new_password: str) -> User:
    user = get_user_or_404(db, user_id)
    user.password_hash = hash_password(new_password)

    record_audit_log(
        db,
        actor_id=admin.user_id,
        action="admin.user.password_reset",
        resource_type="user",
        resource_id=user.user_id,
        detail={"email": user.email},
    )

    db.commit()

    return user


# Gán hoặc đổi gói dịch vụ đang hoạt động cho người dùng và ghi nhật ký thao tác
def assign_user_plan(
    db: Session,
    *,
    admin: User,
    user_id: str,
    plan_id: str
) -> AdminUserActiveSubscription:
    user = get_user_or_404(db, user_id)
    plan = (
        db.query(Plan)
        .filter(Plan.plan_id == plan_id, Plan.deleted_at.is_(None))
        .first()
    )

    if plan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy gói dịch vụ"
        )

    if not plan.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Gói dịch vụ này đang tạm ngừng cung cấp nên chưa thể gán cho người dùng."
        )

    # Hủy các yêu cầu đăng ký & hóa đơn đang chờ thanh toán cũ (nếu có) trước khi gán gói mới
    cancel_pending_orders(db, user.user_id)

    subscription = assign_plan_to_user(db, user_id=user.user_id, plan=plan)
    db.flush()

    record_audit_log(
        db,
        actor_id=admin.user_id,
        action="admin.user.plan_updated",
        resource_type="user",
        resource_id=user.user_id,
        detail={"email": user.email, "plan_id": plan.plan_id, "plan_name": plan.name},
    )

    db.commit()
    db.refresh(subscription)

    return AdminUserActiveSubscription(
        subscription_id=subscription.subscription_id,
        plan_id=plan.plan_id,
        plan_name=plan.name,
        storage_quota_bytes=subscription.storage_limit_bytes,
        status=subscription.status,
        start_at=subscription.start_date,
        end_at=subscription.end_date,
    )
