from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models.user import User


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.query(User).filter(User.email == email).first()


def create_user(
    db: Session,
    username: str,
    email: str,
    password: str
) -> User:
    user = User(
        username=username,
        email=email,
        password_hash=hash_password(password),
        role="user",
        status="active"
    )

    db.add(user)

    try:
        db.commit()
    except IntegrityError:
        # UNIQUE index trên email chặn trùng lặp, kể cả khi
        # 2 request đăng ký cùng email gửi đồng thời
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email đã được sử dụng"
        )

    db.refresh(user)

    return user


def change_password(
    db: Session,
    user: User,
    old_password: str,
    new_password: str
) -> None:
    if not verify_password(old_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Mật khẩu hiện tại không đúng"
        )

    if verify_password(new_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Mật khẩu mới phải khác mật khẩu hiện tại"
        )

    user.password_hash = hash_password(new_password)
    user.hashed_password = user.password_hash
    db.commit()
