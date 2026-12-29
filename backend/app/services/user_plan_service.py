import uuid
from datetime import datetime, timedelta
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.billing import Invoice, Subscription
from app.models.plan import Plan
from app.models.user import User
from app.schemas.user_plan import (
    PendingInvoiceInfo,
    SelectPlanResponse,
    UserPlanItem,
    UserPlansOverviewResponse,
    UserSubscriptionInfo,
)
from app.services.audit_service import record_audit_log
from app.services.storage_service import (
    CYCLE_DURATION_DAYS,
    assign_plan_to_user,
    cancel_pending_orders,
    format_bytes,
    get_user_active_subscription,
)

# Thời hạn thanh toán mặc định của hóa đơn chờ xử lý (ngày)
PENDING_INVOICE_DUE_DAYS = 7


def _is_free_plan(plan: Plan) -> bool:
    return plan.price <= Decimal("0.00") or plan.billing_cycle == "free"


def _generate_invoice_number(now: datetime) -> str:
    """Sinh mã hóa đơn duy nhất dạng INV-YYYYMMDD-XXXXXXXX."""
    return f"INV-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"


def _to_subscription_info(sub: Subscription, plan: Plan) -> UserSubscriptionInfo:
    return UserSubscriptionInfo(
        subscription_id=sub.subscription_id,
        plan_id=plan.plan_id,
        plan_name=plan.plan_name,
        storage_quota_bytes=int(plan.storage_quota_bytes),
        storage_quota_formatted=format_bytes(int(plan.storage_quota_bytes)),
        price=plan.price,
        billing_cycle=plan.billing_cycle,
        status=sub.status,
        start_at=sub.start_at,
        end_at=sub.end_at,
    )


def _to_pending_invoice_info(inv: Invoice, plan: Plan) -> PendingInvoiceInfo:
    return PendingInvoiceInfo(
        invoice_id=inv.invoice_id,
        invoice_number=inv.invoice_number,
        subscription_id=inv.subscription_id,
        plan_name=plan.plan_name,
        amount=inv.amount,
        status=inv.status,
        issued_at=inv.issued_at,
        due_at=inv.due_at,
    )


def _get_latest_pending_order(
    db: Session,
    user_id: str
) -> tuple[Subscription, Plan, Invoice | None] | None:
    """Lấy đăng ký đang chờ thanh toán mới nhất của người dùng (nếu có)."""
    row = (
        db.query(Subscription, Plan)
        .join(Plan, Subscription.plan_id == Plan.plan_id)
        .filter(
            Subscription.user_id == user_id,
            Subscription.status == "pending",
        )
        .order_by(Subscription.created_at.desc())
        .first()
    )

    if row is None:
        return None

    sub, plan = row
    invoice = (
        db.query(Invoice)
        .filter(
            Invoice.subscription_id == sub.subscription_id,
            Invoice.status == "pending",
        )
        .order_by(Invoice.issued_at.desc())
        .first()
    )

    return sub, plan, invoice


def get_available_plans_for_user(db: Session, user: User) -> UserPlansOverviewResponse:
    """Lấy danh sách các gói đang cung cấp cùng gói hiện tại và hóa đơn chờ (nếu có)."""
    active = get_user_active_subscription(db, user.user_id)
    pending = _get_latest_pending_order(db, user.user_id)

    current_sub_info = _to_subscription_info(*active) if active is not None else None
    current_plan_id = active[1].plan_id if active is not None else None

    pending_invoice_info = None
    pending_plan_id = None
    if pending is not None:
        _, pending_plan, pending_invoice = pending
        pending_plan_id = pending_plan.plan_id
        if pending_invoice is not None:
            pending_invoice_info = _to_pending_invoice_info(pending_invoice, pending_plan)

    plans = (
        db.query(Plan)
        .filter(
            Plan.deleted_at.is_(None),
            Plan.is_active.is_(True),
        )
        .order_by(Plan.price.asc(), Plan.storage_quota_bytes.asc(), Plan.created_at.asc())
        .all()
    )

    items = [
        UserPlanItem(
            plan_id=plan.plan_id,
            plan_name=plan.plan_name,
            description=plan.description,
            storage_quota_bytes=int(plan.storage_quota_bytes),
            storage_quota_formatted=format_bytes(int(plan.storage_quota_bytes)),
            price=plan.price,
            billing_cycle=plan.billing_cycle,
            is_default=plan.is_default,
            is_current=plan.plan_id == current_plan_id,
            is_pending=plan.plan_id == pending_plan_id,
        )
        for plan in plans
    ]

    return UserPlansOverviewResponse(
        current_subscription=current_sub_info,
        pending_invoice=pending_invoice_info,
        plans=items,
    )


def select_plan_for_user(db: Session, *, user: User, plan_id: str) -> SelectPlanResponse:
    """
    Người dùng chọn một gói dịch vụ:
    - Gói miễn phí (price == 0 hoặc billing_cycle == "free"): kích hoạt ngay lập tức.
    - Gói trả phí (price > 0): tạo Subscription (pending) + Invoice (pending) chờ thanh toán.

    Điểm nối cho phần Thanh toán (làm sau):
      Khi thanh toán thành công, module thanh toán chỉ cần:
      1. Ghi Payment(invoice_id=..., status="succeeded", paid_at=now, ...)
      2. Cập nhật Invoice.status = "paid"
      3. Hủy Subscription active cũ của user và đổi Subscription pending này thành status="active"
    """
    plan = (
        db.query(Plan)
        .filter(Plan.plan_id == plan_id, Plan.deleted_at.is_(None))
        .first()
    )

    if plan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy gói dịch vụ",
        )

    if not plan.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Gói dịch vụ này hiện tạm ngừng cung cấp",
        )

    active = get_user_active_subscription(db, user.user_id)
    if active is not None and active[1].plan_id == plan.plan_id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Bạn đang sử dụng gói {plan.plan_name} rồi.",
        )

    is_free = _is_free_plan(plan)

    # Không cho phép tự hạ thẳng từ gói trả phí còn hạn xuống gói miễn phí (tránh mất gói đã thanh toán)
    if is_free and active is not None and not _is_free_plan(active[1]):
        active_sub, active_plan = active
        expiry_note = (
            f" (hạn đến {active_sub.end_at.strftime('%d/%m/%Y')})"
            if active_sub.end_at
            else ""
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Bạn đang sử dụng gói trả phí {active_plan.plan_name}{expiry_note}. "
                "Không thể tự hạ xuống gói miễn phí khi gói còn hạn; nếu cần hỗ trợ, vui lòng liên hệ quản trị viên."
            ),
        )

    # Hủy các đơn pending cũ (nếu có) để tránh tạo nhiều hóa đơn chờ trùng lặp
    cancel_pending_orders(db, user.user_id)

    if is_free:
        subscription = assign_plan_to_user(db, user_id=user.user_id, plan=plan)
        db.flush()

        record_audit_log(
            db,
            actor_id=user.user_id,
            action="user.plan.activated",
            resource_type="subscription",
            resource_id=subscription.subscription_id,
            detail={"plan_id": plan.plan_id, "plan_name": plan.plan_name},
        )

        db.commit()
        db.refresh(subscription)

        return SelectPlanResponse(
            action="activated",
            message=f"Đã chuyển sang gói {plan.plan_name} ({format_bytes(int(plan.storage_quota_bytes))}).",
            subscription=_to_subscription_info(subscription, plan),
            invoice=None,
        )

    # Gói trả phí: giữ nguyên gói hiện tại cho đến khi hoàn tất thanh toán
    now = datetime.utcnow()
    days = CYCLE_DURATION_DAYS.get(plan.billing_cycle)
    end_at = now + timedelta(days=days) if days else None

    subscription = Subscription(
        user_id=user.user_id,
        plan_id=plan.plan_id,
        start_at=now,
        end_at=end_at,
        status="pending",
    )
    db.add(subscription)
    db.flush()

    invoice = Invoice(
        subscription_id=subscription.subscription_id,
        invoice_number=_generate_invoice_number(now),
        amount=plan.price,
        issued_at=now,
        due_at=now + timedelta(days=PENDING_INVOICE_DUE_DAYS),
        status="pending",
    )
    db.add(invoice)
    db.flush()

    record_audit_log(
        db,
        actor_id=user.user_id,
        action="user.plan.pending_order_created",
        resource_type="invoice",
        resource_id=invoice.invoice_id,
        detail={
            "plan_id": plan.plan_id,
            "plan_name": plan.plan_name,
            "invoice_number": invoice.invoice_number,
            "amount": str(invoice.amount),
        },
    )

    db.commit()
    db.refresh(subscription)
    db.refresh(invoice)

    return SelectPlanResponse(
        action="pending_payment",
        message=(
            f"Đã ghi nhận yêu cầu chọn gói {plan.plan_name} "
            f"(mã hóa đơn {invoice.invoice_number}). Chức năng thanh toán sẽ được hoàn thiện sau."
        ),
        subscription=_to_subscription_info(subscription, plan),
        invoice=_to_pending_invoice_info(invoice, plan),
    )


def cancel_pending_plan_order(db: Session, *, user: User) -> int:
    """Hủy yêu cầu chọn gói đang chờ thanh toán của người dùng."""
    cancelled_count = cancel_pending_orders(db, user.user_id)

    if cancelled_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Hiện không có yêu cầu nâng cấp gói nào đang chờ thanh toán.",
        )

    record_audit_log(
        db,
        actor_id=user.user_id,
        action="user.plan.pending_order_cancelled",
        resource_type="subscription",
        detail={"cancelled_count": cancelled_count},
    )

    db.commit()
    return cancelled_count
