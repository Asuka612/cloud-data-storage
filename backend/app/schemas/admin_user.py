from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.schemas.auth import _check_password_bytes


class AdminUserItem(BaseModel):
    user_id: str
    username: str
    email: str
    role: str
    status: str
    created_at: datetime
    updated_at: datetime
    file_count: int = 0
    used_bytes: int = 0
    quota_bytes: int
    active_plan_name: str | None = None


class AdminUserFileItem(BaseModel):
    file_id: str
    file_name: str
    mime_type: str | None
    size_bytes: int
    uploaded_at: datetime

    model_config = {"from_attributes": True}


class AdminUserActiveSubscription(BaseModel):
    subscription_id: str
    plan_id: str
    plan_name: str
    storage_quota_bytes: int
    status: str
    start_at: datetime
    end_at: datetime | None


class AdminUserDetailResponse(BaseModel):
    user_id: str
    username: str
    email: str
    role: str
    status: str
    created_at: datetime
    updated_at: datetime
    file_count: int
    used_bytes: int
    used_formatted: str
    quota_bytes: int
    quota_formatted: str
    remaining_bytes: int
    remaining_formatted: str
    usage_percentage: float
    active_subscription: AdminUserActiveSubscription | None = None
    recent_files: list[AdminUserFileItem]


class AdminResetPasswordRequest(BaseModel):
    new_password: str = Field(min_length=8, max_length=72)

    @field_validator("new_password")
    @classmethod
    def check_password_length(cls, value: str) -> str:
        return _check_password_bytes(value)


class AdminAssignPlanRequest(BaseModel):
    plan_id: str = Field(min_length=1, max_length=36)
