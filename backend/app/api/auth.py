from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse
)
from app.services import auth_service

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=UserResponse, status_code=201)
def register(
    payload: RegisterRequest,
    db: Session = Depends(get_db)
):
    return auth_service.register_user(
        db,
        username=payload.username,
        email=payload.email,
        password=payload.password
    )


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    db: Session = Depends(get_db)
):
    user, token = auth_service.login_user(
        db,
        email=payload.email,
        password=payload.password
    )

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
