import os
from pathlib import Path

from dotenv import load_dotenv

# Đọc cấu hình từ backend/.env
BACKEND_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BACKEND_DIR / ".env")

# Khóa bí mật dùng để ký JWT - bắt buộc phải có, không được hardcode
JWT_SECRET = os.getenv("JWT_SECRET") or os.getenv("JWT_SECRET_KEY")

if not JWT_SECRET:
    raise RuntimeError("JWT_SECRET chưa được cấu hình!")

# Chỉ cho phép đúng thuật toán này khi verify token
JWT_ALGORITHM = "HS256"

# Thời hạn của access token (mặc định 8 giờ)
ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv(
        "ACCESS_TOKEN_EXPIRE_MINUTES",
        os.getenv("JWT_ACCESS_TOKEN_MINUTES", "480")
    )
)

# Hạn mức lưu trữ mặc định của mỗi người dùng (byte)
DEFAULT_STORAGE_QUOTA_BYTES = int(
    os.getenv("STORAGE_QUOTA_BYTES", "1073741824")
)
