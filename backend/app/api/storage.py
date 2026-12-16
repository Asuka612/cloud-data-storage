from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.services.billing_service import get_current_plan, get_used_storage_bytes

router = APIRouter(
    prefix="/api/storage",
    tags=["Storage Management"],
    dependencies=[Depends(get_current_user)]
)


def format_bytes(size):
    if size < 1024:
        return f"{size} B"

    if size < 1024 ** 2:
        return f"{size / 1024:.2f} KB"

    if size < 1024 ** 3:
        return f"{size / (1024 ** 2):.2f} MB"

    return f"{size / (1024 ** 3):.2f} GB"


@router.get("/usage")
def get_storage_usage(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    plan = get_current_plan(db, current_user.user_id)
    quota_bytes = plan.storage_limit_bytes
    used_bytes = get_used_storage_bytes(db, current_user.user_id)

    # Tính dung lượng còn lại
    remaining_bytes = max(
        quota_bytes - used_bytes,
        0
    )

    # Tính phần trăm sử dụng
    usage_percentage = (
        round(used_bytes / quota_bytes * 100, 2)
        if quota_bytes > 0
        else 0
    )

    return {
        "message": "Storage usage retrieved successfully",
        "data": {
            "plan_name": plan.name,
            "used_bytes": used_bytes,
            "used": format_bytes(used_bytes),

            "quota_bytes": quota_bytes,
            "quota": format_bytes(quota_bytes),

            "remaining_bytes": remaining_bytes,
            "remaining": format_bytes(remaining_bytes),

            "usage_percentage": usage_percentage
        }
    }
