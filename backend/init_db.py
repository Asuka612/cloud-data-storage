import os
from decimal import Decimal
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import inspect, text

BACKEND_DIR = Path(__file__).resolve().parent
load_dotenv(BACKEND_DIR / ".env")

import app.models.audit_log  # noqa: E402,F401
import app.models.billing  # noqa: E402,F401
import app.models.file  # noqa: E402,F401
import app.models.plan  # noqa: E402,F401
import app.models.user  # noqa: E402,F401
from app.core.security import hash_password  # noqa: E402
from app.database.connection import Base, SessionLocal, engine  # noqa: E402
from app.models.plan import Plan  # noqa: E402
from app.models.user import User  # noqa: E402
from app.services.storage_service import (  # noqa: E402
    assign_plan_to_user,
    get_default_free_plan,
    get_user_active_subscription,
)


def migrate_plans_table():
    """Bổ sung cột is_default và deleted_at cho bảng plans nếu CSDL đã tạo từ trước."""
    inspector = inspect(engine)
    if "plans" not in inspector.get_table_names():
        return

    existing_cols = {col["name"] for col in inspector.get_columns("plans")}

    with engine.begin() as conn:
        if "is_default" not in existing_cols:
            conn.execute(text("ALTER TABLE plans ADD COLUMN is_default BOOLEAN NOT NULL DEFAULT FALSE"))
            print("đã thêm cột plans.is_default")

        if "deleted_at" not in existing_cols:
            conn.execute(text("ALTER TABLE plans ADD COLUMN deleted_at DATETIME NULL"))
            print("đã thêm cột plans.deleted_at")


# Tạo toàn bộ bảng theo model và bổ sung cột mới nếu cần
Base.metadata.create_all(bind=engine)
migrate_plans_table()
print("tables:", sorted(Base.metadata.tables))

# Tạo tài khoản quản trị mặc định nếu chưa có
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@cloudvault.vn")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "Admin@12345")

DEFAULT_PLANS = [
    {
        "plan_name": "Free",
        "description": "Gói miễn phí mặc định cho người dùng mới.",
        "storage_quota_bytes": 1 * 1024 ** 3,  # 1 GB
        "price": Decimal("0.00"),
        "billing_cycle": "free",
        "is_default": True,
        "is_active": True,
    },
    {
        "plan_name": "Basic",
        "description": "Gói lưu trữ cá nhân dung lượng 10 GB.",
        "storage_quota_bytes": 10 * 1024 ** 3,  # 10 GB
        "price": Decimal("49000.00"),
        "billing_cycle": "monthly",
        "is_default": False,
        "is_active": True,
    },
    {
        "plan_name": "Pro",
        "description": "Gói lưu trữ nâng cao dung lượng 50 GB.",
        "storage_quota_bytes": 50 * 1024 ** 3,  # 50 GB
        "price": Decimal("149000.00"),
        "billing_cycle": "monthly",
        "is_default": False,
        "is_active": True,
    },
]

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

    for plan_data in DEFAULT_PLANS:
        plan_exists = (
            db.query(Plan)
            .filter(Plan.plan_name == plan_data["plan_name"])
            .first()
        )
        if not plan_exists:
            db.add(Plan(**plan_data))
            print("đã tạo gói dịch vụ:", plan_data["plan_name"])
        elif plan_data["is_default"]:
            changed = False
            if not plan_exists.is_default:
                plan_exists.is_default = True
                changed = True
            if plan_exists.price != Decimal("0.00") or plan_exists.billing_cycle != "free" or not plan_exists.is_active:
                plan_exists.price = Decimal("0.00")
                plan_exists.billing_cycle = "free"
                plan_exists.is_active = True
                changed = True
            if changed:
                print("đã chuẩn hóa gói mặc định:", plan_exists.plan_name)

    db.commit()

    # Gán gói miễn phí mặc định cho các tài khoản người dùng chưa có gói đang hoạt động
    free_plan = get_default_free_plan(db)
    if free_plan is not None:
        regular_users = db.query(User).filter(User.role == "user").all()
        assigned_count = 0

        for u in regular_users:
            if get_user_active_subscription(db, u.user_id) is None:
                assign_plan_to_user(db, user_id=u.user_id, plan=free_plan)
                assigned_count += 1

        if assigned_count:
            db.commit()
            print(f"đã gán gói {free_plan.plan_name} cho {assigned_count} người dùng hiện có")
finally:
    db.close()
