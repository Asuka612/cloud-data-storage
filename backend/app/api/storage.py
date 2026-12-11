import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database.connection import get_db
from app.models.file import File as FileModel


# Đọc cấu hình
BACKEND_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BACKEND_DIR / ".env")

STORAGE_QUOTA_BYTES = int(
    os.getenv("STORAGE_QUOTA_BYTES", 1073741824)
)

router = APIRouter(
    prefix="/api/storage",
    tags=["Storage Management"]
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
    db: Session = Depends(get_db)
):
    # Tính tổng dung lượng file chưa bị xóa
    used_bytes = (
        db.query(
            func.coalesce(func.sum(FileModel.size_bytes), 0)
        )
        .filter(FileModel.deleted_at.is_(None))
        .scalar()
    )

    # Tính dung lượng còn lại
    remaining_bytes = max(
        STORAGE_QUOTA_BYTES - used_bytes,
        0
    )

    # Tính phần trăm sử dụng
    usage_percentage = (
        round(used_bytes / STORAGE_QUOTA_BYTES * 100, 2)
        if STORAGE_QUOTA_BYTES > 0
        else 0
    )

    return {
        "message": "Storage usage retrieved successfully",
        "data": {
            "used_bytes": used_bytes,
            "used": format_bytes(used_bytes),

            "quota_bytes": STORAGE_QUOTA_BYTES,
            "quota": format_bytes(STORAGE_QUOTA_BYTES),

            "remaining_bytes": remaining_bytes,
            "remaining": format_bytes(remaining_bytes),

            "usage_percentage": usage_percentage
        }
    }