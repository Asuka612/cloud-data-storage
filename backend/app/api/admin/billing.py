from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.auth import require_admin
from app.dependencies.pagination import Pagination, get_pagination
from app.models.user import User
from app.schemas.billing import (
    INVOICE_STATUS_PATTERN,
    PAYMENT_STATUS_PATTERN,
    SUBSCRIPTION_STATUS_PATTERN,
    InvoiceDetailResponse,
    InvoiceItem,
    PaymentItem,
    RevenueResponse,
    SubscriptionItem,
)
from app.schemas.common import Page
from app.services import billing_service

# Bộ định tuyến quản lý thanh toán, gói đăng ký, hóa đơn và doanh thu (dành cho quản trị viên)
router = APIRouter(tags=["Admin - Billing"])


# Lấy danh sách gói đăng ký của người dùng (hỗ trợ lọc theo trạng thái, mã người dùng, mã gói và phân trang)
@router.get("/subscriptions", response_model=Page[SubscriptionItem])
def list_subscriptions(
    sub_status: str | None = Query(default=None, alias="status", pattern=SUBSCRIPTION_STATUS_PATTERN),
    user_id: str | None = Query(default=None),
    plan_id: str | None = Query(default=None),
    pagination: Pagination = Depends(get_pagination),
    db: Session = Depends(get_db)
):
    return billing_service.list_subscriptions(
        db,
        status_filter=sub_status,
        user_id=user_id,
        plan_id=plan_id,
        pagination=pagination,
    )


# Duyệt yêu cầu đăng ký gói đang chờ xử lý (kích hoạt gói, đánh dấu hóa đơn đã thanh toán, ghi nhận giao dịch)
@router.post("/subscriptions/{subscription_id}/approve", response_model=SubscriptionItem)
def approve_subscription(
    subscription_id: str,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    return billing_service.approve_pending_subscription(
        db, admin=admin, subscription_id=subscription_id
    )


# Hủy yêu cầu đăng ký gói đang chờ xử lý (kèm hủy hóa đơn chờ liên quan nếu có)
@router.post("/subscriptions/{subscription_id}/cancel", response_model=SubscriptionItem)
def cancel_subscription(
    subscription_id: str,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    return billing_service.cancel_pending_subscription(
        db, admin=admin, subscription_id=subscription_id
    )


# Lấy danh sách hóa đơn (lọc theo trạng thái, người dùng, từ khóa tìm kiếm, khoảng thời gian và phân trang)
@router.get("/invoices", response_model=Page[InvoiceItem])
def list_invoices(
    invoice_status: str | None = Query(default=None, alias="status", pattern=INVOICE_STATUS_PATTERN),
    user_id: str | None = Query(default=None),
    search: str | None = Query(default=None, description="Tìm theo mã hóa đơn, tên hoặc email"),
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
    pagination: Pagination = Depends(get_pagination),
    db: Session = Depends(get_db)
):
    return billing_service.list_invoices(
        db,
        status_filter=invoice_status,
        user_id=user_id,
        search=search,
        date_from=date_from,
        date_to=date_to,
        pagination=pagination,
    )


# Lấy thông tin chi tiết của một hóa đơn theo mã hóa đơn (kèm danh sách các giao dịch thanh toán liên quan)
@router.get("/invoices/{invoice_id}", response_model=InvoiceDetailResponse)
def get_invoice_detail(
    invoice_id: str,
    db: Session = Depends(get_db)
):
    return billing_service.get_invoice_detail(db, invoice_id)


# Lấy danh sách giao dịch thanh toán (lọc theo trạng thái, phương thức, người dùng, từ khóa, khoảng ngày và phân trang)
@router.get("/payments", response_model=Page[PaymentItem])
def list_payments(
    payment_status: str | None = Query(default=None, alias="status", pattern=PAYMENT_STATUS_PATTERN),
    payment_method: str | None = Query(default=None),
    user_id: str | None = Query(default=None),
    search: str | None = Query(default=None, description="Tìm theo mã giao dịch, mã hóa đơn hoặc email"),
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
    pagination: Pagination = Depends(get_pagination),
    db: Session = Depends(get_db)
):
    return billing_service.list_payments(
        db,
        status_filter=payment_status,
        payment_method=payment_method,
        user_id=user_id,
        search=search,
        date_from=date_from,
        date_to=date_to,
        pagination=pagination,
    )


# Lấy thông tin chi tiết một giao dịch thanh toán theo mã giao dịch (payment_id)
@router.get("/payments/{payment_id}", response_model=PaymentItem)
def get_payment_detail(
    payment_id: str,
    db: Session = Depends(get_db)
):
    return billing_service.get_payment_detail(db, payment_id)


# Lấy báo cáo tổng quan doanh thu (tổng tiền, số giao dịch, phân tích theo gói dịch vụ và theo tháng)
@router.get("/revenue", response_model=RevenueResponse)
def get_revenue_summary(
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
    db: Session = Depends(get_db)
):
    return billing_service.get_revenue_summary(db, date_from=date_from, date_to=date_to)
