from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class TopStorageUserItem(BaseModel):
    user_id: str
    username: str
    email: str
    file_count: int
    used_bytes: int
    used_formatted: str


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


class ComponentHealth(BaseModel):
    status: str
    latency_ms: float
    detail: str


class SystemHealthResponse(BaseModel):
    status: str
    checked_at: datetime
    database: ComponentHealth
    storage: ComponentHealth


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
