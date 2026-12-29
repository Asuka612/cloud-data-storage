from datetime import datetime, timedelta

from sqlalchemy import and_, func, or_
from sqlalchemy.orm import Session

from app.core.config import DEFAULT_STORAGE_QUOTA_BYTES
from app.models.billing import Invoice, Subscription
from app.models.file import File as FileModel
from app.models.plan import Plan

CYCLE_DURATION_DAYS = {
    "monthly": 30,
    "quarterly": 90,
    "yearly": 365,
}


def format_bytes(size: int) -> str:
    if size < 1024:
        return f"{size} B"

    if size < 1024 ** 2:
        return f"{size / 1024:.2f} KB"

    if size < 1024 ** 3:
        return f"{size / (1024 ** 2):.2f} MB"

    return f"{size / (1024 ** 3):.2f} GB"


def active_subscription_filter(now: datetime | None = None):
    """Điều kiện SQL: đăng ký đang hoạt động và chưa hết hạn."""
    now = now or datetime.utcnow()

    return and_(
        Subscription.status == "active",
        or_(Subscription.end_at.is_(None), Subscription.end_at > now)
    )


def get_default_free_plan(db: Session) -> Plan | None:
    """Tìm gói mặc định đang cung cấp (ưu tiên cờ is_default=True)."""
    plan = (
        db.query(Plan)
        .filter(
            Plan.is_default.is_(True),
            Plan.deleted_at.is_(None),
            Plan.is_active.is_(True),
        )
        .order_by(Plan.created_at.asc())
        .first()
    )

    if plan is not None:
        return plan

    return (
        db.query(Plan)
        .filter(
            Plan.billing_cycle == "free",
            Plan.deleted_at.is_(None),
            Plan.is_active.is_(True),
        )
        .order_by(Plan.created_at.asc())
        .first()
    )


def cancel_pending_orders(db: Session, user_id: str) -> int:
    """Hủy các đơn đăng ký và hóa đơn đang chờ thanh toán cũ của người dùng."""
    pending_sub_ids = [
        row[0]
        for row in (
            db.query(Subscription.subscription_id)
            .filter(
                Subscription.user_id == user_id,
                Subscription.status == "pending",
            )
            .all()
        )
    ]

    if not pending_sub_ids:
        return 0

    db.query(Invoice).filter(
        Invoice.subscription_id.in_(pending_sub_ids),
        Invoice.status == "pending",
    ).update({"status": "cancelled"}, synchronize_session=False)

    db.query(Subscription).filter(
        Subscription.subscription_id.in_(pending_sub_ids),
    ).update({"status": "cancelled"}, synchronize_session=False)

    return len(pending_sub_ids)


def assign_plan_to_user(db: Session, *, user_id: str, plan: Plan) -> Subscription:
    """Hủy gói đang hoạt động cũ (nếu có) và gán gói mới cho người dùng."""
    now = datetime.utcnow()

    db.query(Subscription).filter(
        Subscription.user_id == user_id,
        Subscription.status == "active",
    ).update({"status": "cancelled"}, synchronize_session=False)

    days = CYCLE_DURATION_DAYS.get(plan.billing_cycle)
    end_at = now + timedelta(days=days) if days else None

    subscription = Subscription(
        user_id=user_id,
        plan_id=plan.plan_id,
        start_at=now,
        end_at=end_at,
        status="active",
    )

    db.add(subscription)
    return subscription


def get_user_active_subscription(
    db: Session,
    user_id: str
) -> tuple[Subscription, Plan] | None:
    row = (
        db.query(Subscription, Plan)
        .join(Plan, Subscription.plan_id == Plan.plan_id)
        .filter(Subscription.user_id == user_id, active_subscription_filter())
        .order_by(Subscription.start_at.desc())
        .first()
    )

    if row is None:
        return None

    return row[0], row[1]


def get_user_quota_bytes(db: Session, user_id: str) -> int:
    """Hạn mức theo gói đang hoạt động, không có gói thì dùng mặc định."""
    active = get_user_active_subscription(db, user_id)

    if active is not None:
        _, plan = active
        return int(plan.storage_quota_bytes)

    return DEFAULT_STORAGE_QUOTA_BYTES


def get_user_used_bytes(db: Session, user_id: str) -> int:
    used = (
        db.query(func.coalesce(func.sum(FileModel.size_bytes), 0))
        .filter(
            FileModel.user_id == user_id,
            FileModel.deleted_at.is_(None)
        )
        .scalar()
    )

    return int(used or 0)
