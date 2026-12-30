from datetime import datetime, timedelta

from sqlalchemy import and_, func, or_
from sqlalchemy.orm import Session

from app.core.config import DEFAULT_STORAGE_QUOTA_BYTES
from app.models.billing import Invoice, Plan, Subscription, Transaction
from app.models.file import File as FileModel


def active_subscription_filter():
    """Điều kiện lọc subscription đang hoạt động."""
    now = datetime.utcnow()

    return and_(
        Subscription.status == "ACTIVE",
        or_(
            Subscription.end_date.is_(None),
            Subscription.end_date >= now,
        ),
    )


def get_user_active_subscription(db: Session, user_id: str):
    """Trả về (subscription, plan) mới nhất đang hoạt động."""
    return (
        db.query(Subscription, Plan)
        .join(Plan, Subscription.plan_id == Plan.plan_id)
        .filter(
            Subscription.user_id == user_id,
            active_subscription_filter(),
        )
        .order_by(
            Subscription.start_date.desc(),
            Subscription.created_at.desc(),
        )
        .first()
    )


def get_user_quota_bytes(db: Session, user_id: str) -> int:
    """Lấy dung lượng theo subscription hiện tại."""
    active = get_user_active_subscription(db, user_id)

    if active is not None:
        subscription, plan = active
        return int(
            subscription.storage_limit_bytes
            or plan.storage_limit_bytes
        )

    return int(DEFAULT_STORAGE_QUOTA_BYTES)


def get_user_used_bytes(db: Session, user_id: str) -> int:
    """Tổng dung lượng file chưa bị xóa của người dùng."""
    result = (
        db.query(func.coalesce(func.sum(FileModel.size_bytes), 0))
        .filter(
            FileModel.user_id == user_id,
            FileModel.deleted_at.is_(None),
        )
        .scalar()
    )

    return int(result or 0)


def format_bytes(value: int) -> str:
    """Chuyển số byte thành chuỗi dễ đọc."""
    value = max(int(value or 0), 0)
    units = ["B", "KB", "MB", "GB", "TB", "PB"]

    size = float(value)

    for unit in units:
        if size < 1024 or unit == units[-1]:
            return f"{size:.2f} {unit}"
        size /= 1024

    return f"{size:.2f} PB"


def cancel_pending_orders(db: Session, user_id: str) -> None:
    """
    Hủy các subscription đang chờ thanh toán và hóa đơn chưa thanh toán.
    Không thay đổi hóa đơn PAID hoặc giao dịch đã hoàn tất.
    """
    pending_subscriptions = (
        db.query(Subscription)
        .filter(
            Subscription.user_id == user_id,
            Subscription.status == "PENDING",
        )
        .with_for_update()
        .all()
    )

    if not pending_subscriptions:
        return

    subscription_ids = [
        subscription.subscription_id
        for subscription in pending_subscriptions
    ]

    for subscription in pending_subscriptions:
        subscription.status = "CANCELLED"

    unpaid_invoices = (
        db.query(Invoice)
        .filter(
            Invoice.subscription_id.in_(subscription_ids),
            Invoice.status == "UNPAID",
        )
        .with_for_update()
        .all()
    )

    invoice_ids = [invoice.invoice_id for invoice in unpaid_invoices]

    for invoice in unpaid_invoices:
        invoice.status = "CANCELLED"

    if invoice_ids:
        pending_transactions = (
            db.query(Transaction)
            .filter(
                Transaction.invoice_id.in_(invoice_ids),
                Transaction.status == "PENDING",
            )
            .with_for_update()
            .all()
        )

        for transaction in pending_transactions:
            transaction.status = "CANCELLED"
            transaction.failure_reason = (
                "Order cancelled by administrator"
            )

    db.flush()


def assign_plan_to_user(
    db: Session,
    *,
    user_id: str,
    plan: Plan,
) -> Subscription:
    """
    Admin gán gói trực tiếp cho người dùng.
    Subscription mới được kích hoạt ngay, không tạo hóa đơn thanh toán.
    """
    now = datetime.utcnow()

    # Kết thúc các subscription hiện tại khi admin chủ động đổi gói.
    active_subscriptions = (
        db.query(Subscription)
        .filter(
            Subscription.user_id == user_id,
            active_subscription_filter(),
        )
        .with_for_update()
        .all()
    )

    for old_subscription in active_subscriptions:
        old_subscription.status = "CANCELLED"

    billing_days = int(plan.billing_days)

    end_date = (
        now + timedelta(days=billing_days)
        if billing_days > 0
        else None
    )

    subscription = Subscription(
        user_id=user_id,
        plan_id=plan.plan_id,
        status="ACTIVE",
        storage_limit_bytes=plan.storage_limit_bytes,
        billing_days=billing_days,
        start_date=now,
        end_date=end_date,
    )

    db.add(subscription)
    db.flush()

    return subscription
