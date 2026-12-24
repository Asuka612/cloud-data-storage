from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel

SUBSCRIPTION_STATUS_PATTERN = "^(pending|active|expired|cancelled)$"
INVOICE_STATUS_PATTERN = "^(pending|paid|failed|cancelled|refunded)$"
PAYMENT_STATUS_PATTERN = "^(pending|succeeded|failed|refunded)$"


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


class PaymentSummary(BaseModel):
    payment_id: str
    transaction_reference: str
    payment_method: str
    amount: Decimal
    status: str
    paid_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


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


class InvoiceDetailResponse(InvoiceItem):
    payments: list[PaymentSummary]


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


class RevenueByPlanItem(BaseModel):
    plan_id: str
    plan_name: str
    total_revenue: Decimal
    payment_count: int


class RevenueByMonthItem(BaseModel):
    month: str
    total_revenue: Decimal
    payment_count: int


class RevenueResponse(BaseModel):
    total_revenue: Decimal
    total_succeeded_payments: int
    total_failed_payments: int
    total_pending_payments: int
    total_paid_invoices: int
    total_pending_invoices: int
    by_plan: list[RevenueByPlanItem]
    by_month: list[RevenueByMonthItem]
