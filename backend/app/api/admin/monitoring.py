from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.auth import require_admin, require_admin_allow_db_down
from app.dependencies.pagination import Pagination, get_pagination
from app.schemas.common import Page
from app.schemas.monitoring import (
    AuditLogItem,
    SystemHealthResponse,
    SystemStatsResponse,
)
from app.services import monitoring_service

# Bộ định tuyến giám sát hệ thống, thống kê tổng quan và nhật ký thao tác (Audit Logs)
router = APIRouter(tags=["Admin - Monitoring"])


# Lấy số liệu thống kê tổng quan hệ thống (tổng người dùng, dung lượng lưu trữ, tệp, doanh thu...)
@router.get("/stats", response_model=SystemStatsResponse, dependencies=[Depends(require_admin)])
def get_system_stats(
    db: Session = Depends(get_db)
):
    return monitoring_service.get_system_stats(db)


# Kiểm tra tình trạng hoạt động (sức khỏe) của hệ thống: CSDL MySQL, kho lưu trữ MinIO...
# Dùng require_admin_allow_db_down để vẫn kiểm tra được ngay cả khi CSDL đang mất kết nối
@router.get(
    "/system/health",
    response_model=SystemHealthResponse,
    dependencies=[Depends(require_admin_allow_db_down)],
)
def get_system_health():
    return monitoring_service.get_system_health()


# Lấy danh sách nhật ký thao tác quản trị (lọc theo hành động, loại tài nguyên, người thực hiện, khoảng thời gian)
@router.get("/audit-logs", response_model=Page[AuditLogItem], dependencies=[Depends(require_admin)])
def list_audit_logs(
    action: str | None = Query(default=None),
    resource_type: str | None = Query(default=None),
    actor_id: str | None = Query(default=None),
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
    pagination: Pagination = Depends(get_pagination),
    db: Session = Depends(get_db)
):
    return monitoring_service.list_audit_logs(
        db,
        action=action,
        resource_type=resource_type,
        actor_id=actor_id,
        date_from=date_from,
        date_to=date_to,
        pagination=pagination,
    )
