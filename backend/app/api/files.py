
import hashlib
import os
import uuid
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

from fastapi import (
    APIRouter,
    Depends,
    File as FastAPIFile,
    HTTPException,
    UploadFile
)
from fastapi.responses import StreamingResponse
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.auth import get_current_user
from app.models.file import File as FileModel
from app.models.user import User
from app.services.billing_service import get_active_quota_bytes
from app.storage.silo_client import silo_client, S3_BUCKET


router = APIRouter(
    prefix="/api/files",
    tags=["File Management"],
    dependencies=[Depends(get_current_user)]
)


# =====================================================
# 1. UPLOAD FILE
# =====================================================

@router.post("/upload")
def upload_file(
    upload: UploadFile = FastAPIFile(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        # Kiểm tra tên file
        if not upload.filename:
            raise HTTPException(
                status_code=400,
                detail="File name is required"
            )

        # Lấy tên file an toàn
        file_name = upload.filename.replace("\\", "/").split("/")[-1]

        # Tạo object_key duy nhất
        file_extension = Path(file_name).suffix
        object_key = f"{uuid.uuid4().hex}{file_extension}"

        # Lấy loại file
        mime_type = upload.content_type or "application/octet-stream"

        # Tính kích thước file
        upload.file.seek(0, os.SEEK_END)
        file_size = upload.file.tell()
        upload.file.seek(0)

        # Kiểm tra dung lượng đang sử dụng của CHÍNH người dùng này
        used_bytes = (
            db.query(
                func.coalesce(func.sum(FileModel.size_bytes), 0)
            )
            .filter(
                FileModel.user_id == current_user.user_id,
                FileModel.deleted_at.is_(None)
            )
            .scalar()
        )

        used_bytes = int(used_bytes or 0)
        quota_bytes = get_active_quota_bytes(db, current_user.user_id)

        # Kiểm tra dung lượng còn lại
        if used_bytes + file_size > quota_bytes:
            remaining_bytes = max(
                quota_bytes - used_bytes,
                0
            )

            raise HTTPException(
                status_code=413,
                detail={
                    "message": "Dung lượng lưu trữ không đủ!",
                    "file_size_bytes": file_size,
                    "used_bytes": used_bytes,
                    "remaining_bytes": remaining_bytes,
                    "quota_bytes": quota_bytes
                }
            )

        # Tính SHA-256 checksum
        sha256 = hashlib.sha256()

        while True:
            chunk = upload.file.read(1024 * 1024)

            if not chunk:
                break

            sha256.update(chunk)

        checksum = sha256.hexdigest()

        # Đưa nội dung file lên Silo
        upload.file.seek(0)

        try:
            silo_client.put_object(
                bucket_name=S3_BUCKET,
                object_name=object_key,
                data=upload.file,
                length=file_size,
                content_type=mime_type
            )

        except Exception as error:
            raise HTTPException(
                status_code=502,
                detail=f"Storage upload failed: {str(error)}"
            ) from error

        # Lưu Metadata vào MySQL
        try:
            new_file = FileModel(
                file_name=file_name,
                object_key=object_key,
                mime_type=mime_type,
                size_bytes=file_size,
                checksum=checksum,
                user_id=current_user.user_id
            )

            db.add(new_file)
            db.commit()
            db.refresh(new_file)

            return {
                "message": "File uploaded successfully",
                "data": {
                    "file_id": new_file.file_id,
                    "file_name": new_file.file_name,
                    "object_key": new_file.object_key,
                    "mime_type": new_file.mime_type,
                    "size_bytes": new_file.size_bytes,
                    "checksum": new_file.checksum,
                    "uploaded_at": new_file.uploaded_at
                }
            }

        except Exception as error:
            db.rollback()

            # Nếu lưu Metadata thất bại, xóa file khỏi Silo
            try:
                silo_client.remove_object(
                    S3_BUCKET,
                    object_key
                )
            except Exception:
                pass

            raise HTTPException(
                status_code=500,
                detail=f"Database save failed: {str(error)}"
            ) from error

    finally:
        upload.file.close()


# =====================================================
# 2. VIEW FILES
# =====================================================

@router.get("")
def get_files(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Chỉ lấy file của chính người dùng đang đăng nhập
    files = (
        db.query(FileModel)
        .filter(
            FileModel.user_id == current_user.user_id,
            FileModel.deleted_at.is_(None)
        )
        .order_by(FileModel.uploaded_at.desc())
        .all()
    )

    return {
        "message": "Files retrieved successfully",
        "total": len(files),
        "data": [
            {
                "file_id": file.file_id,
                "file_name": file.file_name,
                "object_key": file.object_key,
                "mime_type": file.mime_type,
                "size_bytes": file.size_bytes,
                "checksum": file.checksum,
                "uploaded_at": file.uploaded_at
            }
            for file in files
        ]
    }


# =====================================================
# 3. DOWNLOAD FILE
# =====================================================

@router.get("/{file_id}/download")
def download_file(
    file_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Tìm file trong Database (chỉ trong số file của người dùng này)
    file_record = (
        db.query(FileModel)
        .filter(
            FileModel.file_id == file_id,
            FileModel.user_id == current_user.user_id,
            FileModel.deleted_at.is_(None)
        )
        .first()
    )

    if not file_record:
        raise HTTPException(
            status_code=404,
            detail="File not found"
        )

    # Lấy nội dung file từ Silo
    try:
        response = silo_client.get_object(
            S3_BUCKET,
            file_record.object_key
        )

    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail=f"Storage download failed: {str(error)}"
        ) from error

    # Trả file theo dạng streaming
    def file_iterator():
        try:
            for chunk in response.stream(32 * 1024):
                yield chunk
        finally:
            response.close()
            response.release_conn()

    # Giữ đúng tên file khi tải xuống
    filename = quote(file_record.file_name, safe="")

    headers = {
        "Content-Disposition":
            f"attachment; filename*=UTF-8''{filename}"
    }

    return StreamingResponse(
        file_iterator(),
        media_type=file_record.mime_type or "application/octet-stream",
        headers=headers
    )


# =====================================================
# 4. DELETE FILE - SOFT DELETE
# =====================================================

@router.delete("/{file_id}")
def delete_file(
    file_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    file_record = (
        db.query(FileModel)
        .filter(
            FileModel.file_id == file_id,
            FileModel.user_id == current_user.user_id,
            FileModel.deleted_at.is_(None)
        )
        .first()
    )

    if not file_record:
        raise HTTPException(
            status_code=404,
            detail="File not found"
        )

    # Chỉ đánh dấu đã xóa, KHÔNG xóa Object khỏi Silo
    file_record.deleted_at = datetime.utcnow()

    try:
        db.commit()
        db.refresh(file_record)

    except Exception as error:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to move file to trash"
        ) from error

    return {
        "message": "File moved to trash successfully",
        "file_id": file_id,
        "file_name": file_record.file_name,
        "deleted_at": file_record.deleted_at
    }
# =====================================================
# 5. VIEW TRASH
# =====================================================

@router.get("/trash")
def get_trash(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    files = (
        db.query(FileModel)
        .filter(
            FileModel.user_id == current_user.user_id,
            FileModel.deleted_at.isnot(None)
        )
        .order_by(FileModel.deleted_at.desc())
        .all()
    )

    return {
        "message": "Trash retrieved successfully",
        "total": len(files),
        "data": [
            {
                "file_id": file.file_id,
                "file_name": file.file_name,
                "mime_type": file.mime_type,
                "size_bytes": file.size_bytes,
                "uploaded_at": file.uploaded_at,
                "deleted_at": file.deleted_at
            }
            for file in files
        ]
    }
# =====================================================
# 6. RESTORE FILE
# =====================================================

@router.post("/{file_id}/restore")
def restore_file(
    file_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    file_record = (
        db.query(FileModel)
        .filter(
            FileModel.file_id == file_id,
            FileModel.user_id == current_user.user_id,
            FileModel.deleted_at.isnot(None)
        )
        .first()
    )

    if not file_record:
        raise HTTPException(
            status_code=404,
            detail="Deleted file not found"
        )

    # Kiểm tra dung lượng trước khi khôi phục
    used_bytes = (
        db.query(
            func.coalesce(func.sum(FileModel.size_bytes), 0)
        )
        .filter(
            FileModel.user_id == current_user.user_id,
            FileModel.deleted_at.is_(None)
        )
        .scalar()
    )

    used_bytes = int(used_bytes or 0)
    quota_bytes = get_active_quota_bytes(
        db,
        current_user.user_id
    )

    if used_bytes + file_record.size_bytes > quota_bytes:
        raise HTTPException(
            status_code=413,
            detail="Không đủ dung lượng để khôi phục tập tin này."
        )

    # Khôi phục file bằng cách bỏ trạng thái đã xóa
    file_record.deleted_at = None

    try:
        db.commit()
        db.refresh(file_record)

    except Exception as error:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to restore file"
        ) from error

    return {
        "message": "File restored successfully",
        "data": {
            "file_id": file_record.file_id,
            "file_name": file_record.file_name,
            "object_key": file_record.object_key,
            "mime_type": file_record.mime_type,
            "size_bytes": file_record.size_bytes,
            "uploaded_at": file_record.uploaded_at
        }
    }
# =====================================================
# 7. PERMANENTLY DELETE FILE
# =====================================================

@router.delete("/trash/{file_id}/permanent")
def permanently_delete_file(
    file_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Chỉ tìm file đã xóa của chính người dùng
    file_record = (
        db.query(FileModel)
        .filter(
            FileModel.file_id == file_id,
            FileModel.user_id == current_user.user_id,
            FileModel.deleted_at.isnot(None)
        )
        .first()
    )

    if not file_record:
        raise HTTPException(
            status_code=404,
            detail="Deleted file not found"
        )

    # Xóa nội dung thực tế khỏi Silo trước
    try:
        silo_client.remove_object(
            S3_BUCKET,
            file_record.object_key
        )
    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail=f"Permanent storage deletion failed: {str(error)}"
        ) from error

    # Sau khi xóa Object thành công, xóa metadata khỏi MySQL
    try:
        db.delete(file_record)
        db.commit()

    except Exception as error:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Storage object was deleted but database record removal failed"
        ) from error

    return {
        "message": "File permanently deleted",
        "file_id": file_id,
        "file_name": file_record.file_name
    }