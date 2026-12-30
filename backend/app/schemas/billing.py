from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel

# Các biểu thức chính quy kiểm tra trạng thái hợp lệ cho gói đăng ký, hóa đơn và thanh toán
SUBSCRIPTION_STATUS_PATTERN = "^(pending|active|expired|cancelled)$"
INVOICE_STATUS_PATTERN = "^(pending|paid|failed|cancelled|refunded)$"
PAYMENT_STATUS_PATTERN = "^(pending|succeeded|failed|refunded)$"


# Thông tin một lượt đăng ký gói dịch vụ của người dùng
class SubscriptionItem(BaseModel):
    subscription_id: str
    user_id: str
    username: str
    email: str
    plan_id: str
    plan_name: str
    storage_quota_bytes: int
    start_at: datetime
    end_at: datetime | None
    status: str
    created_at: datetime


# Thông tin tóm tắt một giao dịch thanh toán gắn trong chi tiết hóa đơn
class PaymentSummary(BaseModel):
    payment_id: str
    transaction_reference: str
    payment_method: str
    amount: Decimal
    status: str
    paid_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


# Thông tin cơ bản của một hóa đơn (kèm thông tin người dùng và gói dịch vụ)
class InvoiceItem(BaseModel):
    invoice_id: str
    invoice_number: str
    subscription_id: str
    user_id: str
    username: str
    email: str
    plan_id: str
    plan_name: str
    amount: Decimal
    issued_at: datetime
    due_at: datetime | None
    status: str


# Chi tiết đầy đủ của một hóa đơn (kế thừa InvoiceItem và kèm danh sách giao dịch thanh toán)
class InvoiceDetailResponse(InvoiceItem):
    payments: list[PaymentSummary]


# Thông tin chi tiết một giao dịch thanh toán (gộp từ 5 bảng: thanh toán, hóa đơn, đăng ký, người dùng, gói)
class PaymentItem(BaseModel):
    payment_id: str
    invoice_id: str
    invoice_number: str
    subscription_id: str
    user_id: str
    username: str
    email: str
    plan_id: str
    plan_name: str
    transaction_reference: str
    payment_method: str
    amount: Decimal
    status: str
    paid_at: datetime | None
    created_at: datetime


# Mục thống kê doanh thu gom nhóm theo từng gói dịch vụ
class RevenueByPlanItem(BaseModel):
    plan_id: str
    plan_name: str
    total_revenue: Decimal
    payment_count: int


# Mục thống kê doanh thu gom nhóm theo từng tháng (định dạng YYYY-MM)
class RevenueByMonthItem(BaseModel):
    month: str
    total_revenue: Decimal
    payment_count: int


# Báo cáo tổng quan doanh thu toàn hệ thống (tổng tiền, số giao dịch, hóa đơn, theo gói và theo tháng)
class RevenueResponse(BaseModel):
    total_revenue: Decimal
    total_succeeded_payments: int
    total_failed_payments: int
    total_pending_payments: int
    total_paid_invoices: int
    total_pending_invoices: int
    by_plan: list[RevenueByPlanItem]
    by_month: list[RevenueByMonthItem]
