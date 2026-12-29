from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


# Thông tin một gói dịch vụ hiển thị cho người dùng lựa chọn
class UserPlanItem(BaseModel):
    plan_id: str
    plan_name: str
    description: str | None
    storage_quota_bytes: int
    storage_quota_formatted: str
    price: Decimal
    billing_cycle: str
    is_default: bool = False
    is_current: bool = False
    is_pending: bool = False


# Thông tin gói đăng ký hiện tại hoặc đang chờ thanh toán của người dùng
class UserSubscriptionInfo(BaseModel):
    subscription_id: str
    plan_id: str
    plan_name: str
    storage_quota_bytes: int
    storage_quota_formatted: str
    price: Decimal
    billing_cycle: str
    status: str
    start_at: datetime
    end_at: datetime | None


# Thông tin hóa đơn chờ thanh toán (để phần thanh toán của thành viên khác nối tiếp)
class PendingInvoiceInfo(BaseModel):
    invoice_id: str
    invoice_number: str
    subscription_id: str
    plan_name: str
    amount: Decimal
    status: str
    issued_at: datetime
    due_at: datetime | None


# Dữ liệu trả về cho trang Gói dịch vụ của người dùng
class UserPlansOverviewResponse(BaseModel):
    current_subscription: UserSubscriptionInfo | None
    pending_invoice: PendingInvoiceInfo | None
    plans: list[UserPlanItem]


# Kết quả sau khi người dùng bấm chọn một gói dịch vụ
class SelectPlanResponse(BaseModel):
    action: str  # "activated" (gói miễn phí) | "pending_payment" (gói trả phí chờ thanh toán)
    message: str
    subscription: UserSubscriptionInfo
    invoice: PendingInvoiceInfo | None = None
