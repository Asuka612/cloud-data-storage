from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import create_access_token, fake_password_check, verify_password
from app.models.user import User
from app.services.audit_service import record_audit_log
from app.services.user_service import create_user, get_user_by_email


def _log_auth_event(db: Session, user: User, action: str, reason: str | None = None) -> None:
    detail = {"email": user.email}

    if reason:
        detail["reason"] = reason

    record_audit_log(
        db,
        actor_id=user.user_id,
        action=action,
        resource_type="auth",
        resource_id=user.user_id,
        detail=detail,
        commit=True,
    )


def register_user(db: Session, *, username: str, email: str, password: str) -> User:
    user = create_user(db=db, username=username, email=email, password=password)

    record_audit_log(
        db,
        actor_id=user.user_id,
        action="auth.register",
        resource_type="user",
        resource_id=user.user_id,
        detail={"email": user.email},
        commit=True,
    )

    return user


def login_user(db: Session, *, email: str, password: str) -> tuple[User, str]:
    """Xác thực và trả về (user, access_token). Ghi nhật ký cả khi thất bại."""
    user = get_user_by_email(db, email)

    if user is None:
        # Vẫn tốn thời gian băm để không lộ email nào tồn tại
        fake_password_check(password)

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email hoặc mật khẩu không đúng"
        )

    if not verify_password(password, user.password_hash):
        _log_auth_event(db, user, "auth.login_failed", reason="wrong_password")

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email hoặc mật khẩu không đúng"
        )

    if user.status != "active":
        _log_auth_event(db, user, "auth.login_failed", reason="account_locked")

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tài khoản đã bị khóa"
        )

    token = create_access_token(user.user_id, user.role)
    _log_auth_event(db, user, "auth.login")

    return user, token
