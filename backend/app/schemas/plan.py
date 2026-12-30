from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_validator


BillingCycle = Literal[
    "free",
    "monthly",
    "quarterly",
    "yearly",
    "lifetime",
]


class PlanCreateRequest(BaseModel):
    plan_name: str = Field(min_length=2, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    storage_quota_bytes: int = Field(gt=0)
    price: Decimal = Field(ge=0)
    billing_cycle: BillingCycle = "monthly"
    is_active: bool = True

    @field_validator("plan_name")
    @classmethod
    def clean_plan_name(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Tên gói phải có ít nhất 2 ký tự")
        return value

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip() or None


class PlanUpdateRequest(BaseModel):
    plan_name: str | None = Field(default=None, min_length=2, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    storage_quota_bytes: int | None = Field(default=None, gt=0)
    price: Decimal | None = Field(default=None, ge=0)
    billing_cycle: BillingCycle | None = None
    is_active: bool | None = None

    @field_validator("plan_name")
    @classmethod
    def clean_plan_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Tên gói phải có ít nhất 2 ký tự")
        return value

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip() or None


class PlanStatusUpdateRequest(BaseModel):
    is_active: bool


class PlanResponse(BaseModel):
    plan_id: str
    plan_name: str
    description: str | None = None
    storage_quota_bytes: int
    storage_quota_formatted: str
    price: Decimal
    billing_cycle: BillingCycle
    is_default: bool = False
    is_active: bool
    subscriber_count: int = 0
    created_at: datetime
    updated_at: datetime | None = None


class PlanListResponse(BaseModel):
    total: int
    items: list[PlanResponse]


class PlanDeleteResponse(BaseModel):
    message: str
    plan_id: str
    plan_name: str
    soft_deleted: bool = False


class PlanQuotaImpactResponse(BaseModel):
    plan_id: str
    current_storage_quota_bytes: int
    new_storage_quota_bytes: int
    affected_users_count: int