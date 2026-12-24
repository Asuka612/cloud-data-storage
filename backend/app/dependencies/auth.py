from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.database.connection import get_db
from app.models.user import User

# Tự lấy header "Authorization: Bearer <token>"
bearer_scheme = HTTPBearer(auto_error=False)


def _unauthorized(detail: str = "Không xác thực được người dùng") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"}
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db)
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _unauthorized("Thiếu token đăng nhập")

    payload = decode_access_token(credentials.credentials)

    if payload is None:
        raise _unauthorized("Token không hợp lệ hoặc đã hết hạn")

    user_id = payload.get("sub")

    if not user_id:
        raise _unauthorized("Token không hợp lệ")

    # Luôn kiểm tra lại trạng thái trong DB: token còn hạn nhưng
    # tài khoản đã bị khóa thì phải chặn ngay
    user = db.get(User, user_id)

    if user is None:
        raise _unauthorized("Tài khoản không tồn tại")

    if user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tài khoản đã bị khóa"
        )

    return user


def require_admin(
    current_user: User = Depends(get_current_user)
) -> User:
    # Dựa trên dữ liệu DB, không tin role trong token
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Chỉ quản trị viên mới được thực hiện chức năng này"
        )

    return current_user


def require_admin_allow_db_down(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db)
) -> None:
    """Cho phép kiểm tra /system/health ngay cả khi MySQL đang tắt (fallback xác thực JWT)."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _unauthorized("Thiếu token đăng nhập")

    payload = decode_access_token(credentials.credentials)

    if payload is None or not payload.get("sub"):
        raise _unauthorized("Token không hợp lệ hoặc đã hết hạn")

    try:
        user = db.get(User, payload["sub"])
    except SQLAlchemyError:
        # CSDL đang mất kết nối: kiểm tra role từ JWT đã ký bằng JWT_SECRET
        if payload.get("role") != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Chỉ quản trị viên mới được thực hiện chức năng này"
            )
        return

    if user is None:
        raise _unauthorized("Tài khoản không tồn tại")

    if user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tài khoản đã bị khóa"
        )

    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Chỉ quản trị viên mới được thực hiện chức năng này"
        )
