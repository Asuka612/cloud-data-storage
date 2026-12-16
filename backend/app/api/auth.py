from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import (
    create_access_token,
    fake_bcrypt_password_check,
    fake_legacy_password_check,
    fake_password_check,
    hash_password,
    needs_password_rehash,
    verify_password
)
from app.database.connection import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse
)
from app.services.user_service import create_user, get_user_by_email

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=UserResponse, status_code=201)
def register(
    payload: RegisterRequest,
    db: Session = Depends(get_db)
):
    user = create_user(
        db=db,
        username=payload.username,
        email=payload.email,
        password=payload.password
    )

    return user


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    db: Session = Depends(get_db)
):
    user = get_user_by_email(db, payload.email)

    if user is None:
        # Vẫn tốn thời gian băm để không lộ email nào tồn tại
        fake_password_check(payload.password)

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email hoặc mật khẩu không đúng"
        )

    legacy_password_hash = needs_password_rehash(user.password_hash)
    password_is_valid = verify_password(payload.password, user.password_hash)
    if legacy_password_hash:
        fake_bcrypt_password_check(payload.password)
    else:
        fake_legacy_password_check(payload.password)

    if not password_is_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email hoặc mật khẩu không đúng"
        )

    if user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tài khoản đã bị khóa"
        )

    if legacy_password_hash:
        user.password_hash = hash_password(payload.password)
        user.hashed_password = user.password_hash
        db.commit()

    token = create_access_token(user.user_id, user.role)

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": user
    }


@router.post("/logout")
def logout(
    current_user: User = Depends(get_current_user)
):
    # JWT là stateless: đăng xuất = client xóa token.
    # Endpoint này giữ lại để giao diện gọi cho đúng luồng.
    return {
        "message": "Đăng xuất thành công",
        "user_id": current_user.user_id
    }
