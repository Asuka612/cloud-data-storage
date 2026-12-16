from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel


class PlanResponse(BaseModel):
    id: str
    name: str
    price: Decimal
    storage_limit_bytes: int
    duration_days: int
    description: str
    is_active: bool

    model_config = {"from_attributes": True}


class SubscriptionResponse(BaseModel):
    id: str
    user_id: str
    plan_id: str
    start_date: datetime | None
    end_date: datetime | None
    status: str

    model_config = {"from_attributes": True}


class InvoiceResponse(BaseModel):
    id: str
    user_id: str
    subscription_id: str
    amount: Decimal
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class TransactionResponse(BaseModel):
    id: str
    invoice_id: str
    amount: Decimal
    payment_method: str
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class CreateSubscriptionRequest(BaseModel):
    plan_id: str


class MockPaymentRequest(BaseModel):
    result: Literal["success", "failed"]


class CurrentSubscriptionResponse(BaseModel):
    subscription: SubscriptionResponse
    plan: PlanResponse


class CreateSubscriptionResponse(BaseModel):
    subscription: SubscriptionResponse
    invoice: InvoiceResponse | None


class MockPaymentResponse(BaseModel):
    transaction: TransactionResponse
    invoice: InvoiceResponse
    subscription: SubscriptionResponse
