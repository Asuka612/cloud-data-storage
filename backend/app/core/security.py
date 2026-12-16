import base64
import binascii
import hashlib
import hmac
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
LEGACY_PBKDF2_ROUNDS = 600_000

# Hash giả dùng khi không tìm thấy tài khoản, để thời gian phản hồi
# của trường hợp "email không tồn tại" giống trường hợp "sai mật khẩu"
_DUMMY_HASH = bcrypt.hashpw(
    b"dummy-password-for-timing",
    bcrypt.gensalt(rounds=BCRYPT_ROUNDS)
)
_DUMMY_PBKDF2_HASH = (
    "pbkdf2_sha256$"
    f"{LEGACY_PBKDF2_ROUNDS}$dummy-salt$"
    + base64.b64encode(
        hashlib.pbkdf2_hmac(
            "sha256",
            b"dummy-password-for-timing",
            b"dummy-salt",
            LEGACY_PBKDF2_ROUNDS,
            dklen=32
        )
    ).decode("ascii").rstrip("=")
)

# bcrypt chỉ xử lý tối đa 72 byte - schemas/auth.py đã chặn trước
MAX_PASSWORD_BYTES = 72


def _verify_legacy_password(password: str, password_hash: str) -> bool:
    try:
        algorithm, rounds, salt, encoded_digest = password_hash.split("$", 3)
        iterations = int(rounds)
        if algorithm != "pbkdf2_sha256" or not 1 <= iterations <= 2_000_000:
            return False

        encoded_digest += "=" * (-len(encoded_digest) % 4)
        expected_digest = base64.b64decode(encoded_digest, validate=True)
    except (binascii.Error, ValueError):
        return False

    if len(expected_digest) != hashlib.sha256().digest_size:
        return False

    actual_digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        iterations,
        dklen=len(expected_digest)
    )

    return hmac.compare_digest(actual_digest, expected_digest)


def hash_password(password: str) -> str:
    raw = password.encode("utf-8")[:MAX_PASSWORD_BYTES]

    return bcrypt.hashpw(
        raw,
        bcrypt.gensalt(rounds=BCRYPT_ROUNDS)
    ).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    if password_hash.startswith("pbkdf2_sha256$"):
        return _verify_legacy_password(password, password_hash)

    raw = password.encode("utf-8")[:MAX_PASSWORD_BYTES]

    try:
        return bcrypt.checkpw(raw, password_hash.encode("utf-8"))
    except ValueError:
        return False


def needs_password_rehash(password_hash: str) -> bool:
    return password_hash.startswith("pbkdf2_sha256$")


def fake_bcrypt_password_check(password: str) -> None:
    raw = password.encode("utf-8")[:MAX_PASSWORD_BYTES]
    bcrypt.checkpw(raw, _DUMMY_HASH)


def fake_legacy_password_check(password: str) -> None:
    _verify_legacy_password(password, _DUMMY_PBKDF2_HASH)


def fake_password_check(password: str) -> None:
    """Tiêu tốn thời gian tương đương một lần kiểm tra mật khẩu thật."""
    fake_bcrypt_password_check(password)
    fake_legacy_password_check(password)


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
