
import time
from datetime import datetime, timedelta

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.database.connection import check_database_connection
from app.dependencies.pagination import Pagination
from app.models.audit_log import AuditLog
from app.models.billing import Invoice, Plan, Subscription
from app.models.file import File as FileModel
from app.models.user import User
from app.schemas.common import Page
from app.schemas.monitoring import (
    AuditLogItem,
    ComponentHealth,
    SystemHealthResponse,
    SystemStatsResponse,
    TopStorageUserItem,
)

from app.storage.silo_client import check_storage_connection


# Giới hạn số người dùng đứng đầu bảng xếp hạng dung lượng
# và khoảng thời gian tính số người dùng mới.
TOP_STORAGE_USERS_LIMIT = 5
NEW_USER_WINDOW_DAYS = 7
def format_bytes(size: int) -> str:
    """Định dạng dung lượng lưu trữ dễ đọc."""
    size = int(size or 0)

    if size <= 0:
        return "0 B"

    units = ["B", "KB", "MB", "GB", "TB"]
    index = 0
    value = float(size)

    while value >= 1024 and index < len(units) - 1:
        value /= 1024
        index += 1

    return f"{value:.2f} {units[index]}" if index > 0 else f"{int(value)} B"

# =====================================================
# THỐNG KÊ TỔNG QUAN HỆ THỐNG
# =====================================================

def _count(db: Session, column, *conditions) -> int:
    """Đếm số bản ghi theo cột và các điều kiện lọc."""
    query = db.query(func.count(column))

    if conditions:
        query = query.filter(*conditions)

    return int(query.scalar() or 0)


def _get_total_revenue(db: Session) -> int:
    """Tính tổng doanh thu từ các hóa đơn đã thanh toán."""
    total = (
        db.query(func.coalesce(func.sum(Invoice.amount), 0))
        .filter(Invoice.status == "PAID")
        .scalar()
    )

    return int(total or 0)


def _top_storage_users(db: Session) -> list[TopStorageUserItem]:
    """Lấy danh sách 5 người dùng sử dụng nhiều dung lượng nhất."""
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


def get_system_stats(db: Session) -> SystemStatsResponse:
    """Tổng hợp số liệu người dùng, file, gói, đăng ký và doanh thu."""

    now = datetime.utcnow()
    new_user_since = now - timedelta(days=NEW_USER_WINDOW_DAYS)

    total_used_bytes = int(
        db.query(func.coalesce(func.sum(FileModel.size_bytes), 0))
        .filter(FileModel.deleted_at.is_(None))
        .scalar()
        or 0
    )

    return SystemStatsResponse(
        # Người dùng
        total_users=_count(db, User.user_id),
        active_users=_count(
            db, User.user_id,
            User.status == "active"
        ),
        locked_users=_count(
            db, User.user_id,
            User.status == "locked"
        ),
        admin_count=_count(
            db, User.user_id,
            User.role == "admin"
        ),
        new_users_last_7_days=_count(
            db, User.user_id,
            User.created_at >= new_user_since
        ),

        # Tập tin và dung lượng
        total_files=_count(
            db, FileModel.file_id,
            FileModel.deleted_at.is_(None)
        ),
        total_used_bytes=total_used_bytes,
        total_used_formatted=format_bytes(total_used_bytes),

        # Gói dịch vụ
        total_plans=_count(db, Plan.plan_id),
        active_plans=_count(
            db, Plan.plan_id,
            Plan.is_active.is_(True)
        ),

        # Đăng ký gói
        active_subscriptions=_count(
            db,
            Subscription.subscription_id,
            Subscription.status == "ACTIVE",
            Subscription.end_date >= now
        ),

        # Hóa đơn và doanh thu
        total_invoices=_count(db, Invoice.invoice_id),
        paid_invoices=_count(
            db, Invoice.invoice_id,
            Invoice.status == "PAID"
        ),
        pending_invoices=_count(
            db, Invoice.invoice_id,
            Invoice.status == "UNPAID"
        ),
        total_revenue=_get_total_revenue(db),

        # Top người dùng lưu trữ
        top_storage_users=_top_storage_users(db),
    )


# =====================================================
# KIỂM TRA SỨC KHỎE HỆ THỐNG
# =====================================================

def _check_component(
    check,
    ok_detail: str | None,
    error_prefix: str
) -> ComponentHealth:
    """Kiểm tra một thành phần và đo thời gian phản hồi."""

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


def get_system_health() -> SystemHealthResponse:
    """Kiểm tra kết nối MySQL và Cloud Storage Silo."""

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

    overall = (
        "healthy"
        if database.status == storage.status == "ok"
        else "degraded"
    )

    return SystemHealthResponse(
        status=overall,
        checked_at=datetime.utcnow(),
        database=database,
        storage=storage,
    )


# =====================================================
# NHẬT KÝ HOẠT ĐỘNG QUẢN TRỊ (AUDIT LOGS)
# =====================================================

def list_audit_logs(
    db: Session,
    *,
    action: str | None,
    resource_type: str | None,
    actor_id: str | None,
    date_from: datetime | None,
    date_to: datetime | None,
    pagination: Pagination,
) -> Page[AuditLogItem]:
    """Lấy nhật ký hoạt động, hỗ trợ tìm kiếm và phân trang."""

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
        query = query.filter(
            AuditLog.resource_type == resource_type.strip()
        )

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
        total=total,
        skip=pagination.skip,
        limit=pagination.limit,
        items=items,
    )
