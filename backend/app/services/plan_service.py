import re
import unicodedata
import uuid
from datetime import datetime
from decimal import Decimal, InvalidOperation

from fastapi import HTTPException, status
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.billing import Invoice, Plan, Subscription
from app.models.file import File as FileModel
from app.models.user import User
from app.schemas.plan import (
    PlanCreateRequest,
    PlanDeleteResponse,
    PlanListResponse,
    PlanQuotaImpactResponse,
    PlanResponse,
    PlanUpdateRequest,
)
from app.services.audit_service import record_audit_log


# -----------------------------------------------------
# Cấu hình và hàm hỗ trợ
# -----------------------------------------------------

# Model hiện tại lưu thời hạn dưới dạng số ngày.
# Các chu kỳ tương ứng với lựa chọn trên Admin frontend.
BILLING_CYCLE_DAYS = {
    "free": 36500,
    "monthly": 30,
    "quarterly": 90,
    "yearly": 365,
    "lifetime": 36500,
}


def format_bytes(size: int) -> str:
    size = max(int(size or 0), 0)

    units = ["B", "KB", "MB", "GB", "TB", "PB"]
    value = float(size)

    for unit in units:
        if value < 1024 or unit == units[-1]:
            return f"{value:,.2f} {unit}"
        value /= 1024

    return f"{value:,.2f} PB"


def _is_default_plan(plan: Plan) -> bool:
    # Gói mặc định hiện tại được nhận diện bằng plan_code = free.
    return plan.plan_code.lower() == "free"


def _billing_cycle_from_plan(plan: Plan) -> str:
    if plan.price_vnd == 0:
        return "free"

    days = plan.billing_days

    if days == 30:
        return "monthly"
    if days == 90:
        return "quarterly"
    if days == 365:
        return "yearly"
    if days >= 36500:
        return "lifetime"

    # Schema Admin chỉ hỗ trợ các chu kỳ đã định nghĩa.
    return "monthly"


def _billing_days_from_cycle(cycle: str) -> int:
    return BILLING_CYCLE_DAYS[cycle]


def _price_to_vnd(value: Decimal | int | float | str) -> int:
    try:
        price = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Giá gói dịch vụ không hợp lệ.",
        )

    if not price.is_finite() or price < 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Giá gói dịch vụ phải lớn hơn hoặc bằng 0.",
        )

    # Model hiện tại lưu giá bằng số nguyên VND.
    if price != price.to_integral_value():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Giá gói dịch vụ phải là số nguyên VND.",
        )

    return int(price)


def _generate_plan_code(db: Session, plan_name: str) -> str:
    normalized = unicodedata.normalize("NFKD", plan_name)
    ascii_name = normalized.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", ascii_name.lower()).strip("-")
    slug = slug[:20] or "custom"

    # Thêm hậu tố ngẫu nhiên để không đụng plan_code hiện có.
    for _ in range(5):
        code = f"{slug}-{uuid.uuid4().hex[:8]}"

        exists = (
            db.query(Plan.plan_id)
            .filter(Plan.plan_code == code)
            .first()
        )

        if not exists:
            return code

    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="Không thể tạo mã gói dịch vụ.",
    )


def _ensure_name_available(
    db: Session,
    plan_name: str,
    exclude_plan_id: str | None = None,
) -> None:
    query = db.query(Plan).filter(
        func.lower(Plan.name) == plan_name.strip().lower()
    )

    if exclude_plan_id:
        query = query.filter(Plan.plan_id != exclude_plan_id)

    if query.first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Tên gói dịch vụ đã được sử dụng, vui lòng chọn tên khác.",
        )


def _flush_or_conflict(db: Session) -> None:
    try:
        db.flush()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Dữ liệu gói dịch vụ bị trùng hoặc không hợp lệ.",
        ) from error


def get_plan_or_404(db: Session, plan_id: str) -> Plan:
    plan = (
        db.query(Plan)
        .filter(Plan.plan_id == plan_id)
        .first()
    )

    if plan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy gói dịch vụ.",
        )

    return plan


# -----------------------------------------------------
# Subscription helpers
# -----------------------------------------------------

def _active_subscription_filter():
    now = datetime.utcnow()

    return or_(
        Subscription.end_date.is_(None),
        Subscription.end_date >= now,
    )


def count_active_subscribers(
    db: Session,
    plan_ids: list[str],
) -> dict[str, int]:
    if not plan_ids:
        return {}

    rows = (
        db.query(
            Subscription.plan_id,
            func.count(func.distinct(Subscription.user_id)),
        )
        .filter(
            Subscription.plan_id.in_(plan_ids),
            Subscription.status == "ACTIVE",
            _active_subscription_filter(),
        )
        .group_by(Subscription.plan_id)
        .all()
    )

    return {
        plan_id: int(count or 0)
        for plan_id, count in rows
    }


def _has_historical_references(db: Session, plan_id: str) -> bool:
    # Có subscription là phải giữ lại Plan để bảo toàn lịch sử.
    return (
        db.query(Subscription.subscription_id)
        .filter(Subscription.plan_id == plan_id)
        .first()
        is not None
    )


# -----------------------------------------------------
# Chuyển đổi ORM -> API response
# -----------------------------------------------------

def to_plan_response(
    plan: Plan,
    subscriber_count: int = 0,
) -> PlanResponse:
    return PlanResponse(
        plan_id=plan.plan_id,
        plan_name=plan.name,
        description=plan.description or "",
        storage_quota_bytes=plan.storage_limit_bytes,
        storage_quota_formatted=format_bytes(
            plan.storage_limit_bytes
        ),
        price=Decimal(str(plan.price_vnd)),
        billing_cycle=_billing_cycle_from_plan(plan),
        is_default=_is_default_plan(plan),
        is_active=plan.is_active,
        subscriber_count=subscriber_count,
        created_at=plan.created_at,
        # Model hiện tại không có cột updated_at.
        updated_at=None,
    )


def _plan_response_with_count(
    db: Session,
    plan: Plan,
) -> PlanResponse:
    counts = count_active_subscribers(db, [plan.plan_id])

    return to_plan_response(
        plan,
        counts.get(plan.plan_id, 0),
    )


# -----------------------------------------------------
# Queries
# -----------------------------------------------------

def list_plans(
    db: Session,
    *,
    is_active: bool | None = None,
    search: str | None = None,
) -> PlanListResponse:
    query = db.query(Plan)

    if is_active is not None:
        query = query.filter(Plan.is_active == is_active)

    if search and search.strip():
        pattern = f"%{search.strip()}%"

        query = query.filter(
            or_(
                Plan.name.ilike(pattern),
                Plan.description.ilike(pattern),
                Plan.plan_code.ilike(pattern),
            )
        )

    plans = (
        query
        .order_by(Plan.price_vnd.asc(), Plan.created_at.asc())
        .all()
    )

    counts = count_active_subscribers(
        db,
        [plan.plan_id for plan in plans],
    )

    items = [
        to_plan_response(
            plan,
            counts.get(plan.plan_id, 0),
        )
        for plan in plans
    ]

    return PlanListResponse(
        total=len(items),
        items=items,
    )


def get_plan_detail(
    db: Session,
    plan_id: str,
) -> PlanResponse:
    plan = get_plan_or_404(db, plan_id)
    return _plan_response_with_count(db, plan)


def check_plan_quota_impact(
    db: Session,
    *,
    plan_id: str,
    new_storage_quota_bytes: int,
) -> PlanQuotaImpactResponse:
    if new_storage_quota_bytes <= 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Hạn mức lưu trữ phải lớn hơn 0.",
        )

    plan = get_plan_or_404(db, plan_id)

    active_user_ids = (
        db.query(Subscription.user_id)
        .filter(
            Subscription.plan_id == plan.plan_id,
            Subscription.status == "ACTIVE",
            _active_subscription_filter(),
        )
        .distinct()
        .all()
    )

    user_ids = [row[0] for row in active_user_ids]
    affected_count = 0

    if user_ids:
        affected_users = (
            db.query(FileModel.user_id)
            .filter(
                FileModel.user_id.in_(user_ids),
                FileModel.deleted_at.is_(None),
            )
            .group_by(FileModel.user_id)
            .having(
                func.coalesce(func.sum(FileModel.size_bytes), 0)
                > new_storage_quota_bytes
            )
            .all()
        )

        affected_count = len(affected_users)

    return PlanQuotaImpactResponse(
        plan_id=plan.plan_id,
        current_storage_quota_bytes=plan.storage_limit_bytes,
        new_storage_quota_bytes=new_storage_quota_bytes,
        affected_users_count=affected_count,
    )


# -----------------------------------------------------
# Commands
# -----------------------------------------------------

def create_plan(
    db: Session,
    *,
    admin: User,
    payload: PlanCreateRequest,
) -> PlanResponse:
    plan_name = payload.plan_name.strip()

    _ensure_name_available(db, plan_name)

    plan = Plan(
        plan_code=_generate_plan_code(db, plan_name),
        name=plan_name,
        description=payload.description or "",
        storage_limit_bytes=payload.storage_quota_bytes,
        price_vnd=_price_to_vnd(payload.price),
        currency="VND",
        billing_days=_billing_days_from_cycle(
            payload.billing_cycle
        ),
        is_active=payload.is_active,
    )

    try:
        db.add(plan)
        db.flush()

        record_audit_log(
            db,
            actor_id=admin.user_id,
            action="admin.plan.created",
            resource_type="plan",
            resource_id=plan.plan_id,
            detail={
                "plan_name": plan.name,
                "plan_code": plan.plan_code,
                "price": str(plan.price_vnd),
                "storage_quota_bytes": plan.storage_limit_bytes,
                "billing_cycle": payload.billing_cycle,
            },
        )

        db.commit()
        db.refresh(plan)

    except Exception:
        db.rollback()
        raise

    return to_plan_response(plan, 0)


def update_plan(
    db: Session,
    *,
    admin: User,
    plan_id: str,
    payload: PlanUpdateRequest,
) -> PlanResponse:
    plan = get_plan_or_404(db, plan_id)

    updates = payload.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bạn chưa thay đổi thông tin nào của gói dịch vụ.",
        )

    old_values = {
        "plan_name": plan.name,
        "description": plan.description,
        "storage_quota_bytes": plan.storage_limit_bytes,
        "price": plan.price_vnd,
        "billing_cycle": _billing_cycle_from_plan(plan),
        "is_active": plan.is_active,
    }

    if "plan_name" in updates:
        new_name = updates["plan_name"].strip()
        _ensure_name_available(
            db,
            new_name,
            exclude_plan_id=plan.plan_id,
        )
        plan.name = new_name

    if "description" in updates:
        plan.description = updates["description"] or ""

    if "storage_quota_bytes" in updates:
        plan.storage_limit_bytes = updates["storage_quota_bytes"]

    if "price" in updates:
        if _is_default_plan(plan):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Không thể thay đổi giá của gói mặc định.",
            )

        plan.price_vnd = _price_to_vnd(updates["price"])

    if "billing_cycle" in updates:
        if _is_default_plan(plan):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Không thể thay đổi chu kỳ của gói mặc định.",
            )

        plan.billing_days = _billing_days_from_cycle(
            updates["billing_cycle"]
        )

    if "is_active" in updates:
        if _is_default_plan(plan) and not updates["is_active"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Không thể ngừng cung cấp gói mặc định.",
            )

        plan.is_active = updates["is_active"]

    new_values = {
        "plan_name": plan.name,
        "description": plan.description,
        "storage_quota_bytes": plan.storage_limit_bytes,
        "price": plan.price_vnd,
        "billing_cycle": _billing_cycle_from_plan(plan),
        "is_active": plan.is_active,
    }

    changes = {
        field: {
            "from": str(old_values[field]),
            "to": str(new_values[field]),
        }
        for field in old_values
        if old_values[field] != new_values[field]
    }

    if not changes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bạn chưa thay đổi thông tin nào của gói dịch vụ.",
        )

    try:
        db.flush()

        record_audit_log(
            db,
            actor_id=admin.user_id,
            action="admin.plan.updated",
            resource_type="plan",
            resource_id=plan.plan_id,
            detail={
                "plan_name": plan.name,
                "updated_fields": sorted(changes.keys()),
                "changes": changes,
            },
        )

        db.commit()
        db.refresh(plan)

    except Exception:
        db.rollback()
        raise

    return _plan_response_with_count(db, plan)


def update_plan_status(
    db: Session,
    *,
    admin: User,
    plan_id: str,
    is_active: bool,
) -> PlanResponse:
    plan = get_plan_or_404(db, plan_id)

    if _is_default_plan(plan) and not is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Không thể ngừng cung cấp gói mặc định.",
        )

    previous_state = plan.is_active

    if previous_state == is_active:
        return _plan_response_with_count(db, plan)

    plan.is_active = is_active

    try:
        record_audit_log(
            db,
            actor_id=admin.user_id,
            action="admin.plan.status_updated",
            resource_type="plan",
            resource_id=plan.plan_id,
            detail={
                "plan_name": plan.name,
                "from": previous_state,
                "to": is_active,
            },
        )

        db.commit()
        db.refresh(plan)

    except Exception:
        db.rollback()
        raise

    return _plan_response_with_count(db, plan)


def delete_plan(
    db: Session,
    *,
    admin: User,
    plan_id: str,
) -> PlanDeleteResponse:
    plan = get_plan_or_404(db, plan_id)

    if _is_default_plan(plan):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Không thể xóa gói mặc định.",
        )

    active_users_count = count_active_subscribers(
        db,
        [plan.plan_id],
    ).get(plan.plan_id, 0)

    if active_users_count > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Không thể xóa gói vì vẫn có người dùng đăng ký. "
                "Hãy ngừng cung cấp gói trước."
            ),
        )

    plan_name = plan.name

    try:
        if _has_historical_references(db, plan.plan_id):
            # Không có deleted_at trong model hiện tại.
            # Vì vậy giữ nguyên bản ghi và chỉ ngừng cung cấp gói.
            plan.is_active = False
            action = "admin.plan.soft_deleted"
            soft_deleted = True

            message = (
                "Đã ngừng cung cấp gói. "
                "Lịch sử đăng ký và giao dịch vẫn được bảo toàn."
            )

        else:
            db.delete(plan)
            action = "admin.plan.deleted"
            soft_deleted = False
            message = "Xóa gói dịch vụ thành công."

        record_audit_log(
            db,
            actor_id=admin.user_id,
            action=action,
            resource_type="plan",
            resource_id=plan_id,
            detail={"plan_name": plan_name},
        )

        db.commit()

    except Exception:
        db.rollback()
        raise

    return PlanDeleteResponse(
        message=message,
        plan_id=plan_id,
        plan_name=plan_name,
        soft_deleted=soft_deleted,
    )