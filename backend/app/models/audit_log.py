import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.connection import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    log_id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )

    actor_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("users.user_id"),
        nullable=True,
        index=True
    )

    action: Mapped[str] = mapped_column(
        String(80),
        nullable=False,
        index=True
    )

    resource_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True
    )

    resource_id: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True
    )

    detail: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
        index=True
    )
