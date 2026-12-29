import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BACKEND_DIR / ".env")

import app.models.file  # noqa: E402,F401
import app.models.billing  # noqa: E402,F401
import app.models.user  # noqa: E402,F401
from app.core.security import hash_password  # noqa: E402
from app.database.connection import Base, SessionLocal, engine  # noqa: E402
from app.models.user import User  # noqa: E402
from app.services.billing_service import seed_default_plans  # noqa: E402

# Tạo toàn bộ bảng theo model
Base.metadata.create_all(bind=engine)
print("tables:", sorted(Base.metadata.tables))

# Tạo tài khoản quản trị mặc định nếu chưa có
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@cloudvault.vn")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "Admin@12345")

db = SessionLocal()

try:
    existing = db.query(User).filter(User.email == ADMIN_EMAIL).first()

    if existing:
        print("admin đã tồn tại:", ADMIN_EMAIL)
    else:
        db.add(User(
            username="Quản trị viên",
            email=ADMIN_EMAIL,
            password_hash=hash_password(ADMIN_PASSWORD),
            role="admin",
            status="active"
        ))
        db.commit()
        print("đã tạo admin:", ADMIN_EMAIL)

    seed_default_plans(db)
finally:
    db.close()
