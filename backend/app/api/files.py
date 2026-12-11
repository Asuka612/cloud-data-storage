import hashlib
import uuid
from fastapi.responses import StreamingResponse
from urllib.parse import quote
from pathlib import Path

from fastapi import (
    APIRouter,
    Depends,
    File as FastAPIFile,
    HTTPException,
    UploadFile
)
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.file import File as FileModel
from app.storage.silo_client import silo_client, S3_BUCKET


router = APIRouter(
    prefix="/api/files",
    tags=["File Management"]
)


@router.post("/upload")
def upload_file(
    upload: UploadFile = FastAPIFile(...),
    db: Session = Depends(get_db)
):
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

    try:
        # Tính kích thước và checksum
        upload.file.seek(0, 2)
        file_size = upload.file.tell()
        upload.file.seek(0)

        sha256 = hashlib.sha256()

        while True:
            chunk = upload.file.read(1024 * 1024)

            if not chunk:
                break

            sha256.update(chunk)

        checksum = sha256.hexdigest()

        # Đưa nội dung file lên Silo
        upload.file.seek(0)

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
        )

    # Lưu Metadata vào MySQL
    try:
        new_file = FileModel(
            file_name=file_name,
            object_key=object_key,
            mime_type=mime_type,
            size_bytes=file_size,
            checksum=checksum,
            user_id=None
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

        # Nếu lưu Metadata thất bại, xóa file vừa upload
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
        )

    finally:
        upload.file.close()

@router.get("")
def get_files(db: Session = Depends(get_db)):
    # Lấy danh sách file chưa bị xóa
    files = (
        db.query(FileModel)
        .filter(FileModel.deleted_at.is_(None))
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
@router.get("/{file_id}/download")
def download_file(
    file_id: str,
    db: Session = Depends(get_db)
):
    # Tìm file trong Database
    file_record = (
        db.query(FileModel)
        .filter(
            FileModel.file_id == file_id,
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
        )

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