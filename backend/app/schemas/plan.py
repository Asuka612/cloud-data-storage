from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator

BILLING_CYCLE_PATTERN = "^(free|monthly|quarterly|yearly|lifetime)$"


def _clean_plan_name(value: str | None) -> str | None:
    if value is None:
        return None

    cleaned = value.strip()

    if len(cleaned) < 2:
        raise ValueError("Tên gói dịch vụ phải có ít nhất 2 ký tự")

    return cleaned


def _clean_description(value: str | None) -> str | None:
    if value is None:
        return None

    return value.strip() or None


class PlanCreateRequest(BaseModel):
    plan_name: str = Field(min_length=2, max_length=100)
    description: str | None = Field(default=None, max_length=1000)
    storage_quota_bytes: int = Field(gt=0)
    price: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0.00"))
    billing_cycle: str = Field(default="monthly", pattern=BILLING_CYCLE_PATTERN)
    is_active: bool = True

    @field_validator("plan_name")
    @classmethod
    def validate_plan_name(cls, value: str) -> str:
        return _clean_plan_name(value)

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str | None) -> str | None:
        return _clean_description(value)


class PlanUpdateRequest(BaseModel):
    plan_name: str | None = Field(default=None, min_length=2, max_length=100)
    description: str | None = Field(default=None, max_length=1000)
    storage_quota_bytes: int | None = Field(default=None, gt=0)
    price: Decimal | None = Field(default=None, ge=Decimal("0.00"))
    billing_cycle: str | None = Field(default=None, pattern=BILLING_CYCLE_PATTERN)
    is_active: bool | None = None

    @field_validator("plan_name")
    @classmethod
    def validate_plan_name(cls, value: str | None) -> str | None:
        return _clean_plan_name(value)

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str | None) -> str | None:
        return _clean_description(value)


class PlanStatusUpdateRequest(BaseModel):
    is_active: bool


class PlanResponse(BaseModel):
    plan_id: str
    plan_name: str
    description: str | None
    storage_quota_bytes: int
    storage_quota_formatted: str
    price: Decimal
    billing_cycle: str
    is_default: bool = False
    is_active: bool
    subscriber_count: int = 0
    created_at: datetime
    updated_at: datetime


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
