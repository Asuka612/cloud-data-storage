from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator

# Biểu thức chính quy kiểm tra chu kỳ thanh toán hợp lệ của gói dịch vụ
BILLING_CYCLE_PATTERN = "^(free|monthly|quarterly|yearly|lifetime)$"


# Chuẩn hóa tên gói (cắt khoảng trắng thừa và đảm bảo tối thiểu 2 ký tự)
def _clean_plan_name(value: str | None) -> str | None:
    if value is None:
        return None

    cleaned = value.strip()

    if len(cleaned) < 2:
        raise ValueError("Tên gói dịch vụ phải có ít nhất 2 ký tự")

    return cleaned


# Chuẩn hóa mô tả gói (nếu chỉ có khoảng trắng thì chuyển thành None)
def _clean_description(value: str | None) -> str | None:
    if value is None:
        return None

    return value.strip() or None


# Dữ liệu đầu vào khi quản trị viên tạo gói dịch vụ mới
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


# Dữ liệu đầu vào khi quản trị viên cập nhật một phần thông tin gói dịch vụ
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


# Dữ liệu đầu vào khi bật/tắt trạng thái hoạt động của gói dịch vụ
class PlanStatusUpdateRequest(BaseModel):
    is_active: bool


# Dữ liệu phản hồi chi tiết một gói dịch vụ (kèm dung lượng đã định dạng và số người đang đăng ký)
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


# Dữ liệu phản hồi danh sách gói dịch vụ và tổng số lượng
class PlanListResponse(BaseModel):
    total: int
    items: list[PlanResponse]


# Dữ liệu phản hồi sau khi xóa gói dịch vụ (cho biết đã xóa mềm hay xóa cứng)
class PlanDeleteResponse(BaseModel):
    message: str
    plan_id: str
    plan_name: str
    soft_deleted: bool = False


# Dữ liệu phản hồi mức độ ảnh hưởng khi thay đổi hạn mức dung lượng của gói
class PlanQuotaImpactResponse(BaseModel):
    plan_id: str
    current_storage_quota_bytes: int
    new_storage_quota_bytes: int
    affected_users_count: int
