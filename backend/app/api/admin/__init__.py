from fastapi import APIRouter, Depends

from app.api.admin import billing, monitoring, plans, users
from app.dependencies.auth import require_admin

# Router gốc của khu vực quản trị
router = APIRouter(prefix="/api/admin")

router.include_router(users.router, dependencies=[Depends(require_admin)])
router.include_router(plans.router, dependencies=[Depends(require_admin)])
router.include_router(billing.router, dependencies=[Depends(require_admin)])
router.include_router(monitoring.router)
