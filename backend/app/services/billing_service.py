from datetime import datetime

from sqlalchemy.orm import Session

from app.core.config import DEFAULT_STORAGE_QUOTA_BYTES
from app.models.billing import Plan, Subscription

DEFAULT_PLANS = (
    {
        "plan_code": "free",
        "name": "Free",
        "description": "Dung lượng lưu trữ cơ bản.",
        "storage_limit_bytes": 1 * 1024**3,
        "price_vnd": 0,
        "billing_days": 36500,
    },
    {
        "plan_code": "pro",
        "name": "Pro",
        "description": "Dung lượng dành cho nhu cầu cá nhân nâng cao.",
        "storage_limit_bytes": 50 * 1024**3,
        "price_vnd": 49000,
        "billing_days": 30,
    },
    {
        "plan_code": "business",
        "name": "Business",
        "description": "Dung lượng cho nhóm và dự án lớn.",
        "storage_limit_bytes": 200 * 1024**3,
        "price_vnd": 149000,
        "billing_days": 30,
    },
)


def seed_default_plans(db: Session) -> None:
    existing_codes = {
        row[0] for row in db.query(Plan.plan_code).all()
    }

    for plan in DEFAULT_PLANS:
        if plan["plan_code"] not in existing_codes:
            values = dict(plan)
            if values["plan_code"] == "free":
                values["storage_limit_bytes"] = DEFAULT_STORAGE_QUOTA_BYTES
            db.add(Plan(**values))

    db.commit()


def get_active_quota_bytes(db: Session, user_id: str) -> int:
    now = datetime.utcnow()
    subscriptions = (
        db.query(Subscription)
        .filter(
            Subscription.user_id == user_id,
            Subscription.status == "ACTIVE",
        )
        .all()
    )

    active = []
    expired_changed = False
    for subscription in subscriptions:
        if subscription.end_date is None or subscription.end_date < now:
            subscription.status = "EXPIRED"
            expired_changed = True
        else:
            active.append(subscription)

    if expired_changed:
        db.commit()

    if not active:
        return DEFAULT_STORAGE_QUOTA_BYTES

    current = max(active, key=lambda subscription: subscription.end_date)
    return int(current.storage_limit_bytes)
