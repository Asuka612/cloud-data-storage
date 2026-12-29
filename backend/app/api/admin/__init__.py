from fastapi import APIRouter, Depends

from app.api.admin import billing, monitoring, plans, users
from app.dependencies.auth import require_admin

# Router gốc của khu vực quản trị (tất cả API quản trị đều bắt đầu bằng /api/admin)
router = APIRouter(prefix="/api/admin")

# Gắn các nhóm API quản trị và bắt buộc xác thực quyền quản trị viên (require_admin)
router.include_router(users.router, dependencies=[Depends(require_admin)])      # Quản lý người dùng
router.include_router(plans.router, dependencies=[Depends(require_admin)])      # Quản lý gói dịch vụ
router.include_router(billing.router, dependencies=[Depends(require_admin)])    # Quản lý thanh toán, hóa đơn, doanh thu
# Nhóm giám sát tự gắn quyền từng endpoint (riêng /system/health cho phép chạy ngay cả khi CSDL sập)
router.include_router(monitoring.router)
