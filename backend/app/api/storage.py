from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.services.storage_service import (
    format_bytes,
    get_user_quota_bytes,
    get_user_used_bytes,
)

router = APIRouter(
    prefix="/api/storage",
    tags=["Storage Management"],
    dependencies=[Depends(get_current_user)]
)


@router.get("/usage")
def get_storage_usage(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    used_bytes = get_user_used_bytes(db, current_user.user_id)
    quota_bytes = get_user_quota_bytes(db, current_user.user_id)

    remaining_bytes = max(quota_bytes - used_bytes, 0)

    usage_percentage = (
        round(used_bytes / quota_bytes * 100, 2)
        if quota_bytes > 0
        else 0
    )

    return {
        "message": "Storage usage retrieved successfully",
        "data": {
            "used_bytes": used_bytes,
            "used": format_bytes(used_bytes),

            "quota_bytes": quota_bytes,
            "quota": format_bytes(quota_bytes),

            "remaining_bytes": remaining_bytes,
            "remaining": format_bytes(remaining_bytes),

            "usage_percentage": usage_percentage,
            "is_over_quota": used_bytes > quota_bytes
        }
    }
