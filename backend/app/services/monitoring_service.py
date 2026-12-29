import time
from datetime import datetime, timedelta

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.database.connection import check_database_connection
from app.dependencies.pagination import Pagination
from app.models.audit_log import AuditLog
from app.models.billing import Invoice, Subscription
from app.models.file import File as FileModel
from app.models.plan import Plan
from app.models.user import User
from app.schemas.common import Page
from app.schemas.monitoring import (
    AuditLogItem,
    ComponentHealth,
    SystemHealthResponse,
    SystemStatsResponse,
    TopStorageUserItem,
)
from app.services.billing_service import get_total_revenue
from app.services.storage_service import active_subscription_filter, format_bytes
from app.storage.silo_client import check_storage_connection

# Giới hạn số người dùng đứng đầu bảng xếp hạng dung lượng và khung thời gian tính người dùng mới
TOP_STORAGE_USERS_LIMIT = 5
NEW_USER_WINDOW_DAYS = 7


# -----------------------------------------------------
# Thống kê tổng quan hệ thống
# -----------------------------------------------------

# Hàm tiện ích đếm số bản ghi theo một cột và các điều kiện lọc tùy chọn
def _count(db: Session, column, *conditions) -> int:
    query = db.query(func.count(column))

    if conditions:
        query = query.filter(*conditions)

    return int(query.scalar() or 0)


# Lấy danh sách top người dùng sử dụng nhiều dung lượng lưu trữ nhất
def _top_storage_users(db: Session) -> list[TopStorageUserItem]:
    used_sum = func.coalesce(func.sum(FileModel.size_bytes), 0)

    rows = (
        db.query(
            User.user_id,
            User.username,
            User.email,
            func.count(FileModel.file_id),
            used_sum,
        )
        .join(FileModel, FileModel.user_id == User.user_id)
        .filter(FileModel.deleted_at.is_(None))
        .group_by(User.user_id, User.username, User.email)
        .order_by(used_sum.desc())
        .limit(TOP_STORAGE_USERS_LIMIT)
        .all()
    )

    return [
        TopStorageUserItem(
            user_id=uid,
            username=username,
            email=email,
            file_count=int(file_count or 0),
            used_bytes=int(used or 0),
            used_formatted=format_bytes(int(used or 0)),
        )
        for uid, username, email, file_count, used in rows
    ]


# Tổng hợp toàn bộ số liệu thống kê cho bảng điều khiển quản trị (người dùng, tệp, gói, hóa đơn, doanh thu)
def get_system_stats(db: Session) -> SystemStatsResponse:
    new_user_since = datetime.utcnow() - timedelta(days=NEW_USER_WINDOW_DAYS)

    total_used_bytes = int(
        db.query(func.coalesce(func.sum(FileModel.size_bytes), 0))
        .filter(FileModel.deleted_at.is_(None))
        .scalar() or 0
    )

    return SystemStatsResponse(
        total_users=_count(db, User.user_id),
        active_users=_count(db, User.user_id, User.status == "active"),
        locked_users=_count(db, User.user_id, User.status == "locked"),
        admin_count=_count(db, User.user_id, User.role == "admin"),
        new_users_last_7_days=_count(db, User.user_id, User.created_at >= new_user_since),
        total_files=_count(db, FileModel.file_id, FileModel.deleted_at.is_(None)),
        total_used_bytes=total_used_bytes,
        total_used_formatted=format_bytes(total_used_bytes),
        total_plans=_count(db, Plan.plan_id, Plan.deleted_at.is_(None)),
        active_plans=_count(db, Plan.plan_id, Plan.deleted_at.is_(None), Plan.is_active.is_(True)),
        active_subscriptions=_count(db, Subscription.subscription_id, active_subscription_filter()),
        total_invoices=_count(db, Invoice.invoice_id),
        paid_invoices=_count(db, Invoice.invoice_id, Invoice.status == "paid"),
        pending_invoices=_count(db, Invoice.invoice_id, Invoice.status == "pending"),
        total_revenue=get_total_revenue(db),
        top_storage_users=_top_storage_users(db),
    )


# -----------------------------------------------------
# Kiểm tra sức khỏe hệ thống
# -----------------------------------------------------

# Chạy hàm kiểm tra một thành phần (CSDL hoặc kho lưu trữ) và đo thời gian phản hồi (ms)
def _check_component(check, ok_detail: str | None, error_prefix: str) -> ComponentHealth:
    started = time.perf_counter()

    try:
        result = check()
        status_value = "ok"
        detail = ok_detail or str(result)
    except Exception as error:
        status_value = "error"
        detail = f"{error_prefix}: {error}"

    return ComponentHealth(
        status=status_value,
        latency_ms=round((time.perf_counter() - started) * 1000, 2),
        detail=detail,
    )


# Kiểm tra đồng thời tình trạng kết nối CSDL và kho lưu trữ đám mây (healthy nếu cả 2 ổn, ngược lại degraded)
def get_system_health() -> SystemHealthResponse:
    database = _check_component(
        check_database_connection,
        ok_detail="Kết nối cơ sở dữ liệu ổn định",
        error_prefix="Không thể kết nối cơ sở dữ liệu",
    )

    storage = _check_component(
        check_storage_connection,
        ok_detail="Kết nối kho lưu trữ đám mây ổn định",
        error_prefix="Không thể kết nối kho lưu trữ đám mây",
    )

    overall = "healthy" if database.status == storage.status == "ok" else "degraded"

    return SystemHealthResponse(
        status=overall,
        checked_at=datetime.utcnow(),
        database=database,
        storage=storage,
    )


# -----------------------------------------------------
# Nhật ký hoạt động quản trị (Audit Logs)
# -----------------------------------------------------

# Lấy danh sách nhật ký thao tác quản trị (hỗ trợ tìm kiếm, lọc theo loại tài nguyên, người thao tác, khoảng ngày)
def list_audit_logs(
    db: Session,
    *,
    action: str | None,
    resource_type: str | None,
    actor_id: str | None,
    date_from: datetime | None,
    date_to: datetime | None,
    pagination: Pagination
) -> Page[AuditLogItem]:
    query = (
        db.query(AuditLog, User.username, User.email)
        .outerjoin(User, AuditLog.actor_id == User.user_id)
    )

    if action:
        pattern = f"%{action.strip()}%"
        query = query.filter(
            or_(
                AuditLog.action.ilike(pattern),
                User.email.ilike(pattern),
                User.username.ilike(pattern),
                AuditLog.detail.ilike(pattern),
            )
        )

    if resource_type:
        query = query.filter(AuditLog.resource_type == resource_type.strip())

    if actor_id:
        query = query.filter(AuditLog.actor_id == actor_id)

    if date_from:
        query = query.filter(AuditLog.created_at >= date_from)

    if date_to:
        query = query.filter(AuditLog.created_at <= date_to)

    total = query.count()
    rows = (
        query.order_by(AuditLog.created_at.desc())
        .offset(pagination.skip)
        .limit(pagination.limit)
        .all()
    )

    items = [
        AuditLogItem(
            log_id=log.log_id,
            actor_id=log.actor_id,
            actor_username=username,
            actor_email=email,
            action=log.action,
            resource_type=log.resource_type,
            resource_id=log.resource_id,
            detail=log.detail,
            created_at=log.created_at,
        )
        for log, username, email in rows
    ]

    return Page[AuditLogItem](
        total=total, skip=pagination.skip, limit=pagination.limit, items=items
    )
