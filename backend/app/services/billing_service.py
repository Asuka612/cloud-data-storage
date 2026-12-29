import uuid
from collections import defaultdict
from datetime import datetime, timedelta
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Query, Session

from app.dependencies.pagination import Pagination
from app.models.billing import Invoice, Payment, Subscription
from app.models.plan import Plan
from app.models.user import User
from app.schemas.billing import (
    InvoiceDetailResponse,
    InvoiceItem,
    PaymentItem,
    PaymentSummary,
    RevenueByMonthItem,
    RevenueByPlanItem,
    RevenueResponse,
    SubscriptionItem,
)
from app.schemas.common import Page
from app.services.audit_service import record_audit_log
from app.services.storage_service import CYCLE_DURATION_DAYS


# -----------------------------------------------------
# Các hàm hỗ trợ: câu truy vấn gốc và chuyển đổi sang khuôn mẫu trả về
# -----------------------------------------------------

# Áp dụng bộ lọc khoảng thời gian (từ ngày - đến ngày) lên cột ngày tháng bất kỳ
def _apply_date_range(query: Query, column, date_from: datetime | None, date_to: datetime | None) -> Query:
    if date_from:
        query = query.filter(column >= date_from)

    if date_to:
        query = query.filter(column <= date_to)

    return query


# Phân trang truy vấn: trả về tổng số bản ghi và danh sách bản ghi của trang hiện tại
def _paginate(query: Query, order_by, pagination: Pagination) -> tuple[int, list]:
    total = query.count()
    rows = query.order_by(order_by).offset(pagination.skip).limit(pagination.limit).all()
    return total, rows


# Câu truy vấn gốc nối 4 bảng cho hóa đơn: Hóa đơn -> Đăng ký -> Người dùng & Gói dịch vụ
def _invoice_query(db: Session) -> Query:
    return (
        db.query(Invoice, Subscription, User, Plan)
        .join(Subscription, Invoice.subscription_id == Subscription.subscription_id)
        .join(User, Subscription.user_id == User.user_id)
        .join(Plan, Subscription.plan_id == Plan.plan_id)
    )


# Câu truy vấn gốc nối 5 bảng cho giao dịch thanh toán: Thanh toán -> Hóa đơn -> Đăng ký -> Người dùng & Gói dịch vụ
def _payment_query(db: Session) -> Query:
    return (
        db.query(Payment, Invoice, Subscription, User, Plan)
        .join(Invoice, Payment.invoice_id == Invoice.invoice_id)
        .join(Subscription, Invoice.subscription_id == Subscription.subscription_id)
        .join(User, Subscription.user_id == User.user_id)
        .join(Plan, Subscription.plan_id == Plan.plan_id)
    )


# Chuyển dữ liệu 4 bảng thành đối tượng InvoiceItem để trả về client
def _to_invoice_item(inv: Invoice, sub: Subscription, user: User, plan: Plan) -> InvoiceItem:
    return InvoiceItem(
        invoice_id=inv.invoice_id,
        invoice_number=inv.invoice_number,
        subscription_id=sub.subscription_id,
        user_id=user.user_id,
        username=user.username,
        email=user.email,
        plan_id=plan.plan_id,
        plan_name=plan.plan_name,
        amount=inv.amount,
        issued_at=inv.issued_at,
        due_at=inv.due_at,
        status=inv.status,
    )


# Chuyển dữ liệu 5 bảng thành đối tượng PaymentItem để trả về client
def _to_payment_item(pay: Payment, inv: Invoice, sub: Subscription, user: User, plan: Plan) -> PaymentItem:
    return PaymentItem(
        payment_id=pay.payment_id,
        invoice_id=inv.invoice_id,
        invoice_number=inv.invoice_number,
        subscription_id=sub.subscription_id,
        user_id=user.user_id,
        username=user.username,
        email=user.email,
        plan_id=plan.plan_id,
        plan_name=plan.plan_name,
        transaction_reference=pay.transaction_reference,
        payment_method=pay.payment_method,
        amount=pay.amount,
        status=pay.status,
        paid_at=pay.paid_at,
        created_at=pay.created_at,
    )


# -----------------------------------------------------
# Quản lý gói đăng ký (Subscriptions)
# -----------------------------------------------------

# Lấy danh sách gói đăng ký của người dùng kèm bộ lọc và phân trang
def list_subscriptions(
    db: Session,
    *,
    status_filter: str | None,
    user_id: str | None,
    plan_id: str | None,
    pagination: Pagination
) -> Page[SubscriptionItem]:
    query = (
        db.query(Subscription, User, Plan)
        .join(User, Subscription.user_id == User.user_id)
        .join(Plan, Subscription.plan_id == Plan.plan_id)
    )

    if status_filter:
        query = query.filter(Subscription.status == status_filter)

    if user_id:
        query = query.filter(Subscription.user_id == user_id)

    if plan_id:
        query = query.filter(Subscription.plan_id == plan_id)

    total, rows = _paginate(query, Subscription.created_at.desc(), pagination)

    items = [_to_subscription_item(*row) for row in rows]

    return Page[SubscriptionItem](
        total=total, skip=pagination.skip, limit=pagination.limit, items=items
    )


def _to_subscription_item(sub: Subscription, user: User, plan: Plan) -> SubscriptionItem:
    return SubscriptionItem(
        subscription_id=sub.subscription_id,
        user_id=user.user_id,
        username=user.username,
        email=user.email,
        plan_id=plan.plan_id,
        plan_name=plan.plan_name,
        storage_quota_bytes=plan.storage_quota_bytes,
        start_at=sub.start_at,
        end_at=sub.end_at,
        status=sub.status,
        created_at=sub.created_at,
    )


def _get_subscription_row_or_404(db: Session, subscription_id: str) -> tuple[Subscription, User, Plan]:
    row = (
        db.query(Subscription, User, Plan)
        .join(User, Subscription.user_id == User.user_id)
        .join(Plan, Subscription.plan_id == Plan.plan_id)
        .filter(Subscription.subscription_id == subscription_id)
        .first()
    )

    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy lượt đăng ký gói dịch vụ",
        )

    return row


# Duyệt yêu cầu nâng cấp gói đang chờ xử lý: kích hoạt gói, đánh dấu hóa đơn đã thanh toán và ghi nhận giao dịch
def approve_pending_subscription(
    db: Session,
    *,
    admin: User,
    subscription_id: str
) -> SubscriptionItem:
    sub, user, plan = _get_subscription_row_or_404(db, subscription_id)

    if sub.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Chỉ có thể duyệt các lượt đăng ký đang ở trạng thái chờ xử lý.",
        )

    if plan.deleted_at is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Gói dịch vụ này đã bị xóa nên không thể duyệt.",
        )

    now = datetime.utcnow()

    # Hủy các gói đang hoạt động cũ của người dùng
    db.query(Subscription).filter(
        Subscription.user_id == user.user_id,
        Subscription.subscription_id != sub.subscription_id,
        Subscription.status == "active",
    ).update({"status": "cancelled"}, synchronize_session=False)

    # Kích hoạt gói được duyệt và tính lại thời hạn kể từ lúc duyệt
    days = CYCLE_DURATION_DAYS.get(plan.billing_cycle)
    sub.status = "active"
    sub.start_at = now
    sub.end_at = now + timedelta(days=days) if days else None

    # Nếu có hóa đơn chờ gắn với lượt đăng ký này thì đánh dấu đã thanh toán & ghi giao dịch thành công
    invoice = (
        db.query(Invoice)
        .filter(
            Invoice.subscription_id == sub.subscription_id,
            Invoice.status == "pending",
        )
        .order_by(Invoice.issued_at.desc())
        .first()
    )

    detail: dict = {
        "email": user.email,
        "plan_name": plan.plan_name,
    }

    if invoice is not None:
        invoice.status = "paid"
        detail["invoice_number"] = invoice.invoice_number
        detail["amount"] = str(invoice.amount)

        payment = Payment(
            invoice_id=invoice.invoice_id,
            transaction_reference=f"ADM-{now.strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6].upper()}",
            payment_method="manual_admin",
            amount=invoice.amount,
            status="succeeded",
            paid_at=now,
        )
        db.add(payment)

    record_audit_log(
        db,
        actor_id=admin.user_id,
        action="admin.subscription.approved",
        resource_type="subscription",
        resource_id=sub.subscription_id,
        detail=detail,
    )

    db.commit()
    db.refresh(sub)

    return _to_subscription_item(sub, user, plan)


# Hủy yêu cầu nâng cấp gói đang chờ xử lý (và hủy luôn hóa đơn chờ liên quan nếu có)
def cancel_pending_subscription(
    db: Session,
    *,
    admin: User,
    subscription_id: str
) -> SubscriptionItem:
    sub, user, plan = _get_subscription_row_or_404(db, subscription_id)

    if sub.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Chỉ có thể hủy các lượt đăng ký đang ở trạng thái chờ xử lý.",
        )

    sub.status = "cancelled"

    pending_invoices = (
        db.query(Invoice)
        .filter(
            Invoice.subscription_id == sub.subscription_id,
            Invoice.status == "pending",
        )
        .all()
    )

    invoice_numbers = []
    for inv in pending_invoices:
        inv.status = "cancelled"
        invoice_numbers.append(inv.invoice_number)

    detail: dict = {
        "email": user.email,
        "plan_name": plan.plan_name,
    }
    if invoice_numbers:
        detail["invoice_number"] = ", ".join(invoice_numbers)

    record_audit_log(
        db,
        actor_id=admin.user_id,
        action="admin.subscription.cancelled",
        resource_type="subscription",
        resource_id=sub.subscription_id,
        detail=detail,
    )

    db.commit()
    db.refresh(sub)

    return _to_subscription_item(sub, user, plan)


# -----------------------------------------------------
# Quản lý hóa đơn (Invoices)
# -----------------------------------------------------

# Lấy danh sách hóa đơn kèm lọc theo trạng thái, người dùng, từ khóa tìm kiếm, khoảng ngày và phân trang
def list_invoices(
    db: Session,
    *,
    status_filter: str | None,
    user_id: str | None,
    search: str | None,
    date_from: datetime | None,
    date_to: datetime | None,
    pagination: Pagination
) -> Page[InvoiceItem]:
    query = _invoice_query(db)

    if status_filter:
        query = query.filter(Invoice.status == status_filter)

    if user_id:
        query = query.filter(Subscription.user_id == user_id)

    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(or_(
            Invoice.invoice_number.ilike(pattern),
            User.username.ilike(pattern),
            User.email.ilike(pattern),
        ))

    query = _apply_date_range(query, Invoice.issued_at, date_from, date_to)
    total, rows = _paginate(query, Invoice.issued_at.desc(), pagination)

    return Page[InvoiceItem](
        total=total,
        skip=pagination.skip,
        limit=pagination.limit,
        items=[_to_invoice_item(*row) for row in rows],
    )


# Lấy chi tiết một hóa đơn theo mã và toàn bộ lịch sử giao dịch thanh toán của hóa đơn đó
def get_invoice_detail(db: Session, invoice_id: str) -> InvoiceDetailResponse:
    row = _invoice_query(db).filter(Invoice.invoice_id == invoice_id).first()

    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy hóa đơn"
        )

    payments = (
        db.query(Payment)
        .filter(Payment.invoice_id == invoice_id)
        .order_by(Payment.created_at.desc())
        .all()
    )

    return InvoiceDetailResponse(
        **_to_invoice_item(*row).model_dump(),
        payments=[PaymentSummary.model_validate(p) for p in payments],
    )


# -----------------------------------------------------
# Quản lý giao dịch thanh toán (Payments)
# -----------------------------------------------------

# Lấy danh sách giao dịch thanh toán kèm bộ lọc (trạng thái, phương thức, người dùng, từ khóa, ngày) và phân trang
def list_payments(
    db: Session,
    *,
    status_filter: str | None,
    payment_method: str | None,
    user_id: str | None,
    search: str | None,
    date_from: datetime | None,
    date_to: datetime | None,
    pagination: Pagination
) -> Page[PaymentItem]:
    query = _payment_query(db)

    if status_filter:
        query = query.filter(Payment.status == status_filter)

    if payment_method:
        query = query.filter(Payment.payment_method == payment_method.strip())

    if user_id:
        query = query.filter(Subscription.user_id == user_id)

    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(or_(
            Payment.transaction_reference.ilike(pattern),
            Invoice.invoice_number.ilike(pattern),
            User.email.ilike(pattern),
            User.username.ilike(pattern),
        ))

    query = _apply_date_range(query, Payment.created_at, date_from, date_to)
    total, rows = _paginate(query, Payment.created_at.desc(), pagination)

    return Page[PaymentItem](
        total=total,
        skip=pagination.skip,
        limit=pagination.limit,
        items=[_to_payment_item(*row) for row in rows],
    )


# Lấy thông tin chi tiết một giao dịch thanh toán theo mã giao dịch; báo lỗi 404 nếu không tồn tại
def get_payment_detail(db: Session, payment_id: str) -> PaymentItem:
    row = _payment_query(db).filter(Payment.payment_id == payment_id).first()

    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy giao dịch thanh toán"
        )

    return _to_payment_item(*row)


# -----------------------------------------------------
# Báo cáo doanh thu (Revenue)
# -----------------------------------------------------

# Tính tổng doanh thu từ tất cả các giao dịch thanh toán thành công (succeeded)
def get_total_revenue(db: Session) -> Decimal:
    return Decimal(
        db.query(func.coalesce(func.sum(Payment.amount), 0))
        .filter(Payment.status == "succeeded")
        .scalar() or 0
    )


# Thống kê doanh thu và số lượng giao dịch thành công phân theo từng gói dịch vụ
def _revenue_by_plan(db: Session, date_from: datetime | None, date_to: datetime | None) -> list[RevenueByPlanItem]:
    query = (
        db.query(
            Plan.plan_id,
            Plan.plan_name,
            func.coalesce(func.sum(Payment.amount), 0),
            func.count(Payment.payment_id),
        )
        .join(Subscription, Subscription.plan_id == Plan.plan_id)
        .join(Invoice, Invoice.subscription_id == Subscription.subscription_id)
        .join(Payment, Payment.invoice_id == Invoice.invoice_id)
        .filter(Payment.status == "succeeded")
    )

    query = _apply_date_range(query, Payment.created_at, date_from, date_to)

    rows = (
        query.group_by(Plan.plan_id, Plan.plan_name)
        .order_by(func.sum(Payment.amount).desc())
        .all()
    )

    return [
        RevenueByPlanItem(
            plan_id=plan_id,
            plan_name=plan_name,
            total_revenue=Decimal(revenue or 0),
            payment_count=int(count or 0),
        )
        for plan_id, plan_name, revenue, count in rows
    ]


# Thống kê doanh thu và số lượng giao dịch thành công gom nhóm theo từng tháng (YYYY-MM)
def _revenue_by_month(succeeded_payments: list[tuple]) -> list[RevenueByMonthItem]:
    # Gom nhóm trong Python để không phụ thuộc hàm ngày tháng riêng của từng CSDL
    totals: dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))
    counts: dict[str, int] = defaultdict(int)

    for paid_at, created_at, amount in succeeded_payments:
        month = (paid_at or created_at).strftime("%Y-%m")
        totals[month] += Decimal(amount or 0)
        counts[month] += 1

    return [
        RevenueByMonthItem(month=m, total_revenue=totals[m], payment_count=counts[m])
        for m in sorted(totals)
    ]


# Tổng hợp báo cáo doanh thu toàn hệ thống trong khoảng thời gian (tổng tiền, số giao dịch, hóa đơn, theo gói, theo tháng)
def get_revenue_summary(
    db: Session,
    *,
    date_from: datetime | None,
    date_to: datetime | None
) -> RevenueResponse:
    payments = _apply_date_range(db.query(Payment), Payment.created_at, date_from, date_to)
    invoices = _apply_date_range(db.query(Invoice), Invoice.issued_at, date_from, date_to)

    succeeded = payments.filter(Payment.status == "succeeded")

    total_revenue = Decimal(
        succeeded.with_entities(func.coalesce(func.sum(Payment.amount), 0)).scalar() or 0
    )

    succeeded_rows = succeeded.with_entities(
        Payment.paid_at, Payment.created_at, Payment.amount
    ).all()

    return RevenueResponse(
        total_revenue=total_revenue,
        total_succeeded_payments=succeeded.count(),
        total_failed_payments=payments.filter(Payment.status == "failed").count(),
        total_pending_payments=payments.filter(Payment.status == "pending").count(),
        total_paid_invoices=invoices.filter(Invoice.status == "paid").count(),
        total_pending_invoices=invoices.filter(Invoice.status == "pending").count(),
        by_plan=_revenue_by_plan(db, date_from, date_to),
        by_month=_revenue_by_month(succeeded_rows),
    )
