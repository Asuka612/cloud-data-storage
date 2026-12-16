from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.billing import Plan, Subscription
from app.models.file import File as FileModel


def expire_old_subscriptions(db: Session, user_id: str) -> None:
    now = datetime.utcnow()
    subscriptions = (
        db.query(Subscription)
        .filter(
            Subscription.user_id == user_id,
            Subscription.status == "ACTIVE",
            Subscription.end_date <= now,
        )
        .all()
    )

    for subscription in subscriptions:
        subscription.status = "EXPIRED"

    if subscriptions:
        db.commit()


def get_current_plan(db: Session, user_id: str) -> Plan:
    expire_old_subscriptions(db, user_id)

    subscription = (
        db.query(Subscription)
        .filter(
            Subscription.user_id == user_id,
            Subscription.status == "ACTIVE",
        )
        .order_by(Subscription.start_date.desc())
        .first()
    )

    if subscription is not None:
        plan = db.get(Plan, subscription.plan_id)
        if plan is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Không tìm thấy gói của đăng ký đang hoạt động",
            )
        return plan

    free_plan = db.query(Plan).filter(Plan.name == "Free").first()
    if free_plan is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Chưa cấu hình gói Free để cấp hạn mức lưu trữ mặc định",
        )

    return free_plan


def get_used_storage_bytes(db: Session, user_id: str) -> int:
    used_bytes = (
        db.query(func.coalesce(func.sum(FileModel.size_bytes), 0))
        .filter(
            FileModel.user_id == user_id,
            FileModel.deleted_at.is_(None),
        )
        .scalar()
    )
    return int(used_bytes or 0)
