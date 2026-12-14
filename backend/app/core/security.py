from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.config import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    JWT_ALGORITHM,
    JWT_SECRET
)

# Số vòng băm của bcrypt - càng cao càng chậm (an toàn hơn)
BCRYPT_ROUNDS = 12

# Hash giả dùng khi không tìm thấy tài khoản, để thời gian phản hồi
# của trường hợp "email không tồn tại" giống trường hợp "sai mật khẩu"
_DUMMY_HASH = bcrypt.hashpw(
    b"dummy-password-for-timing",
    bcrypt.gensalt(rounds=BCRYPT_ROUNDS)
)

# bcrypt chỉ xử lý tối đa 72 byte - schemas/auth.py đã chặn trước
MAX_PASSWORD_BYTES = 72


def hash_password(password: str) -> str:
    raw = password.encode("utf-8")[:MAX_PASSWORD_BYTES]

    return bcrypt.hashpw(
        raw,
        bcrypt.gensalt(rounds=BCRYPT_ROUNDS)
    ).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    raw = password.encode("utf-8")[:MAX_PASSWORD_BYTES]

    try:
        return bcrypt.checkpw(raw, password_hash.encode("utf-8"))
    except ValueError:
        return False


def fake_password_check(password: str) -> None:
    """Tiêu tốn thời gian tương đương một lần kiểm tra mật khẩu thật."""
    verify_password(password, _DUMMY_HASH.decode("utf-8"))


def create_access_token(user_id: str, role: str) -> str:
    now = datetime.now(timezone.utc)

    payload = {
        "sub": user_id,
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    }

    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> dict | None:
    """Trả về payload nếu token hợp lệ, ngược lại trả về None."""
    try:
        # Cố định thuật toán để chặn tấn công alg=none / đổi thuật toán
        return jwt.decode(
            token,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM]
        )
    except jwt.PyJWTError:
        return None
