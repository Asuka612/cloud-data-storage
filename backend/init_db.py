import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent
load_dotenv(BACKEND_DIR / ".env")

if not os.getenv("JWT_SECRET") and os.getenv("JWT_SECRET_KEY"):
    os.environ["JWT_SECRET"] = os.environ["JWT_SECRET_KEY"]
if not os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES") and os.getenv("JWT_ACCESS_TOKEN_MINUTES"):
    os.environ["ACCESS_TOKEN_EXPIRE_MINUTES"] = os.environ["JWT_ACCESS_TOKEN_MINUTES"]

import app.models.billing  # noqa: E402,F401
import app.models.file  # noqa: E402,F401
import app.models.user  # noqa: E402,F401
from app.core.security import hash_password  # noqa: E402
from app.database.connection import Base, SessionLocal, engine  # noqa: E402
from app.models.billing import Plan  # noqa: E402
from app.models.user import User  # noqa: E402

# Tạo toàn bộ bảng theo model
Base.metadata.create_all(bind=engine)
print("tables:", sorted(Base.metadata.tables))

# Thêm các gói mặc định nếu database chưa có.
DEFAULT_PLANS = [
    {
        "name": "Free",
        "price": 0,
        "storage_limit_bytes": 1073741824,
        "duration_days": 0,
        "description": "Gói miễn phí với 1 GB lưu trữ.",
    },
    {
        "name": "Starter",
        "price": 29000,
        "storage_limit_bytes": 10737418240,
        "duration_days": 30,
        "description": "Gói Starter với 10 GB lưu trữ trong 30 ngày.",
    },
    {
        "name": "Pro",
        "price": 79000,
        "storage_limit_bytes": 53687091200,
        "duration_days": 30,
        "description": "Gói Pro với 50 GB lưu trữ trong 30 ngày.",
    },
    {
        "name": "Business",
        "price": 199000,
        "storage_limit_bytes": 214748364800,
        "duration_days": 30,
        "description": "Gói Business với 200 GB lưu trữ trong 30 ngày.",
    },
]

# Tạo tài khoản quản trị mặc định nếu chưa có
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@cloudvault.vn")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "Admin@12345")

db = SessionLocal()

try:
    existing = db.query(User).filter(User.email == ADMIN_EMAIL).first()

    if existing:
        print("admin already exists:", ADMIN_EMAIL)
    else:
        db.add(User(
            username="Quản trị viên",
            email=ADMIN_EMAIL,
            password_hash=hash_password(ADMIN_PASSWORD),
            role="admin",
            status="active"
        ))
        db.commit()
        print("admin created:", ADMIN_EMAIL)

    for plan_data in DEFAULT_PLANS:
        existing_plan = db.query(Plan).filter(Plan.name == plan_data["name"]).first()
        if existing_plan is None:
            db.add(Plan(**plan_data))

    db.commit()
    print("default plans checked")
finally:
    db.close()
