from datetime import datetime
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.billing import Invoice, Subscription
from app.models.file import File as FileModel
from app.models.plan import Plan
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
from app.services.storage_service import active_subscription_filter, format_bytes


# -----------------------------------------------------
# Các hàm hỗ trợ (Helpers)
# -----------------------------------------------------

# Tìm gói dịch vụ chưa bị xóa mềm theo mã gói; nếu không có thì báo lỗi 404
def get_plan_or_404(db: Session, plan_id: str) -> Plan:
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

    return plan


# Đếm số người dùng đang đăng ký hoạt động theo từng mã gói dịch vụ
def count_active_subscribers(db: Session, plan_ids: list[str]) -> dict[str, int]:
    if not plan_ids:
        return {}

    rows = (
        db.query(Subscription.plan_id, func.count(Subscription.subscription_id))
        .filter(Subscription.plan_id.in_(plan_ids), active_subscription_filter())
        .group_by(Subscription.plan_id)
        .all()
    )

    return {plan_id: int(count or 0) for plan_id, count in rows}


# Chuyển đổi bản ghi gói dịch vụ (ORM) sang khuôn mẫu phản hồi PlanResponse
def to_plan_response(plan: Plan, subscriber_count: int = 0) -> PlanResponse:
    return PlanResponse(
        plan_id=plan.plan_id,
        plan_name=plan.plan_name,
        description=plan.description,
        storage_quota_bytes=plan.storage_quota_bytes,
        storage_quota_formatted=format_bytes(plan.storage_quota_bytes),
        price=plan.price,
        billing_cycle=plan.billing_cycle,
        is_default=plan.is_default,
        is_active=plan.is_active,
        subscriber_count=subscriber_count,
        created_at=plan.created_at,
        updated_at=plan.updated_at,
    )


# Tạo đối tượng PlanResponse kèm theo số lượng người đăng ký hiện tại của gói
def _plan_response_with_count(db: Session, plan: Plan) -> PlanResponse:
    counts = count_active_subscribers(db, [plan.plan_id])
    return to_plan_response(plan, counts.get(plan.plan_id, 0))


def _flush_or_conflict(db: Session) -> None:
    """Flush để bắt lỗi UNIQUE trên plan_name trước khi commit."""
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Tên gói dịch vụ đã được sử dụng, vui lòng chọn tên khác."
        )


def _has_historical_references(db: Session, plan_id: str) -> bool:
    """Kiểm tra gói có lịch sử đăng ký hoặc hóa đơn liên quan hay không."""
    has_sub = (
        db.query(Subscription.subscription_id)
        .filter(Subscription.plan_id == plan_id)
        .first()
        is not None
    )
    if has_sub:
        return True

    has_invoice = (
        db.query(Invoice.invoice_id)
        .join(Subscription, Invoice.subscription_id == Subscription.subscription_id)
        .filter(Subscription.plan_id == plan_id)
        .first()
        is not None
    )
    return has_invoice


# -----------------------------------------------------
# Các hàm truy vấn dữ liệu (Queries)
# -----------------------------------------------------

# Lấy danh sách gói dịch vụ (lọc theo trạng thái kích hoạt và từ khóa tìm kiếm, sắp xếp theo giá tăng dần)
def list_plans(db: Session, *, is_active: bool | None, search: str | None) -> PlanListResponse:
    query = db.query(Plan).filter(Plan.deleted_at.is_(None))

    if is_active is not None:
        query = query.filter(Plan.is_active == is_active)

    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(or_(Plan.plan_name.ilike(pattern), Plan.description.ilike(pattern)))

    plans = query.order_by(Plan.price.asc(), Plan.created_at.asc()).all()
    counts = count_active_subscribers(db, [p.plan_id for p in plans])

    items = [to_plan_response(p, counts.get(p.plan_id, 0)) for p in plans]

    return PlanListResponse(total=len(items), items=items)


# Lấy thông tin chi tiết một gói dịch vụ theo mã gói
def get_plan_detail(db: Session, plan_id: str) -> PlanResponse:
    return _plan_response_with_count(db, get_plan_or_404(db, plan_id))


def check_plan_quota_impact(
    db: Session,
    *,
    plan_id: str,
    new_storage_quota_bytes: int
) -> PlanQuotaImpactResponse:
    """Đếm số người dùng đang dùng gói này có dung lượng vượt quá hạn mức mới."""
    plan = get_plan_or_404(db, plan_id)

    active_user_ids = [
        row[0]
        for row in (
            db.query(Subscription.user_id)
            .filter(Subscription.plan_id == plan.plan_id, active_subscription_filter())
            .distinct()
            .all()
        )
    ]

    affected_count = 0

    if active_user_ids:
        used_subquery = (
            db.query(
                FileModel.user_id,
                func.coalesce(func.sum(FileModel.size_bytes), 0).label("used_bytes"),
            )
            .filter(
                FileModel.user_id.in_(active_user_ids),
                FileModel.deleted_at.is_(None),
            )
            .group_by(FileModel.user_id)
            .having(func.coalesce(func.sum(FileModel.size_bytes), 0) > new_storage_quota_bytes)
            .all()
        )
        affected_count = len(used_subquery)

    return PlanQuotaImpactResponse(
        plan_id=plan.plan_id,
        current_storage_quota_bytes=plan.storage_quota_bytes,
        new_storage_quota_bytes=new_storage_quota_bytes,
        affected_users_count=affected_count,
    )


# -----------------------------------------------------
# Các hàm thay đổi dữ liệu (Commands)
# -----------------------------------------------------

# Tạo gói dịch vụ mới, kiểm tra trùng tên và ghi nhật ký thao tác
def create_plan(db: Session, *, admin: User, payload: PlanCreateRequest) -> PlanResponse:
    plan = Plan(**payload.model_dump())
    db.add(plan)
    _flush_or_conflict(db)

    record_audit_log(
        db,
        actor_id=admin.user_id,
        action="admin.plan.created",
        resource_type="plan",
        resource_id=plan.plan_id,
        detail={
            "plan_name": plan.plan_name,
            "price": str(plan.price),
            "storage_quota_bytes": plan.storage_quota_bytes,
            "billing_cycle": plan.billing_cycle,
        },
    )

    db.commit()
    db.refresh(plan)

    return to_plan_response(plan, 0)


# Cập nhật thông tin gói dịch vụ (gói mặc định luôn giữ giá 0, chu kỳ miễn phí và đang hoạt động)
def update_plan(
    db: Session,
    *,
    admin: User,
    plan_id: str,
    payload: PlanUpdateRequest
) -> PlanResponse:
    plan = get_plan_or_404(db, plan_id)
    updates = payload.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bạn chưa thay đổi thông tin nào của gói dịch vụ."
        )

    changes = {}
    for field, value in updates.items():
        old_value = getattr(plan, field)
        if old_value != value:
            changes[field] = {"from": str(old_value), "to": str(value)}
        setattr(plan, field, value)

    # Khóa an toàn cho gói mặc định: luôn ép cứng giá = 0, chu kỳ free và đang hoạt động
    if plan.is_default:
        plan.price = Decimal("0.00")
        plan.billing_cycle = "free"
        plan.is_active = True

    _flush_or_conflict(db)

    record_audit_log(
        db,
        actor_id=admin.user_id,
        action="admin.plan.updated",
        resource_type="plan",
        resource_id=plan.plan_id,
        detail={
            "updated_fields": sorted(updates),
            "changes": changes,
            "plan_name": plan.plan_name,
        },
    )

    db.commit()
    db.refresh(plan)

    return _plan_response_with_count(db, plan)


# Bật hoặc ngừng cung cấp gói dịch vụ (không cho phép ngừng gói mặc định)
def update_plan_status(db: Session, *, admin: User, plan_id: str, is_active: bool) -> PlanResponse:
    plan = get_plan_or_404(db, plan_id)

    if plan.is_default and not is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Không thể ngừng cung cấp gói mặc định của hệ thống"
        )

    previous_state = plan.is_active
    plan.is_active = is_active

    record_audit_log(
        db,
        actor_id=admin.user_id,
        action="admin.plan.status_updated",
        resource_type="plan",
        resource_id=plan.plan_id,
        detail={"plan_name": plan.plan_name, "from": previous_state, "to": is_active},
    )

    db.commit()
    db.refresh(plan)

    return _plan_response_with_count(db, plan)


# Xóa gói dịch vụ: chặn nếu là gói mặc định/đang có người dùng; xóa mềm nếu có lịch sử giao dịch, ngược lại xóa cứng
def delete_plan(db: Session, *, admin: User, plan_id: str) -> PlanDeleteResponse:
    plan = get_plan_or_404(db, plan_id)

    if plan.is_default:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Không thể xóa gói mặc định"
        )

    active_users_count = count_active_subscribers(db, [plan.plan_id]).get(plan.plan_id, 0)

    if active_users_count > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Không thể xóa gói dịch vụ này vì đang có người dùng đăng ký. Vui lòng chọn 'Ngừng' để tạm dừng cung cấp gói"
        )

    plan_name = plan.plan_name

    # Nếu đã có lịch sử đăng ký/hóa đơn cũ: Xóa mềm để bảo toàn dữ liệu tài chính
    if _has_historical_references(db, plan.plan_id):
        plan.deleted_at = datetime.utcnow()
        plan.is_active = False

        record_audit_log(
            db,
            actor_id=admin.user_id,
            action="admin.plan.soft_deleted",
            resource_type="plan",
            resource_id=plan_id,
            detail={"plan_name": plan_name},
        )

        db.commit()

        return PlanDeleteResponse(
            message="Đã xóa gói dịch vụ khỏi danh sách (lịch sử giao dịch cũ vẫn được lưu trữ)",
            plan_id=plan_id,
            plan_name=plan_name,
            soft_deleted=True,
        )

    # Chưa có bất kỳ dữ liệu tham chiếu nào: Xóa cứng khỏi CSDL
    db.delete(plan)

    record_audit_log(
        db,
        actor_id=admin.user_id,
        action="admin.plan.deleted",
        resource_type="plan",
        resource_id=plan_id,
        detail={"plan_name": plan_name},
    )

    db.commit()

    return PlanDeleteResponse(
        message="Xóa gói dịch vụ thành công",
        plan_id=plan_id,
        plan_name=plan_name,
        soft_deleted=False,
    )
