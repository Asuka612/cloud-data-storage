from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


# Thông tin một người dùng thuộc nhóm sử dụng dung lượng lưu trữ nhiều nhất
class TopStorageUserItem(BaseModel):
    user_id: str
    username: str
    email: str
    file_count: int
    used_bytes: int
    used_formatted: str


# Số liệu thống kê tổng quan hệ thống hiển thị trên bảng điều khiển quản trị
class SystemStatsResponse(BaseModel):
    total_users: int
    active_users: int
    locked_users: int
    admin_count: int
    new_users_last_7_days: int
    total_files: int
    total_used_bytes: int
    total_used_formatted: str
    total_plans: int
    active_plans: int
    active_subscriptions: int
    total_invoices: int
    paid_invoices: int
    pending_invoices: int
    total_revenue: Decimal
    top_storage_users: list[TopStorageUserItem]


# Tình trạng sức khỏe của từng thành phần hệ thống (trạng thái, độ trễ ms, chi tiết)
class ComponentHealth(BaseModel):
    status: str
    latency_ms: float
    detail: str


# Kết quả kiểm tra sức khỏe tổng thể hệ thống (CSDL và kho lưu trữ đám mây)
class SystemHealthResponse(BaseModel):
    status: str
    checked_at: datetime
    database: ComponentHealth
    storage: ComponentHealth


# Một dòng nhật ký thao tác quản trị (ai làm, làm gì, lên tài nguyên nào, vào lúc nào)
class AuditLogItem(BaseModel):
    log_id: str
    actor_id: str | None
    actor_username: str | None
    actor_email: str | None
    action: str
    resource_type: str
    resource_id: str | None
    detail: str | None
    created_at: datetime
