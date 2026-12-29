import json
from typing import Any

from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


# Ghi lại một dòng nhật ký thao tác quản trị (ai thực hiện, hành động gì, tác động lên tài nguyên nào và chi tiết)
def record_audit_log(
    db: Session,
    *,
    actor_id: str | None,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    detail: dict[str, Any] | str | None = None,
    commit: bool = False
) -> AuditLog:
    # Nếu chi tiết là từ điển (dict) thì chuyển thành chuỗi JSON tiếng Việt để lưu vào CSDL
    if isinstance(detail, dict):
        serialized_detail = json.dumps(detail, ensure_ascii=False, default=str)
    else:
        serialized_detail = detail

    entry = AuditLog(
        actor_id=actor_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        detail=serialized_detail
    )

    db.add(entry)

    if commit:
        db.commit()
        db.refresh(entry)

    return entry
