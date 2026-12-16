import os
import unittest
import uuid
from datetime import datetime, timedelta
from io import BytesIO
from unittest.mock import patch


os.environ.setdefault("JWT_SECRET", "test-only-secret-for-unit-tests")

from fastapi import HTTPException, UploadFile  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.api.files import upload_file  # noqa: E402
from app.api.storage import get_storage_usage  # noqa: E402
from app.api.users import get_my_quota  # noqa: E402
from app.database.connection import Base  # noqa: E402
from app.models.billing import Plan, Subscription  # noqa: E402
from app.models.file import File as FileModel  # noqa: E402
from app.models.user import User  # noqa: E402
from app.services.billing_service import get_current_plan, get_used_storage_bytes  # noqa: E402


class StoragePlanLimitTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(self.engine)
        self.session = sessionmaker(bind=self.engine)()

        self.user = User(
            username="Storage test",
            email=f"{uuid.uuid4()}@example.com",
            password_hash="test-hash",
            role="user",
            status="active",
        )
        self.free_plan = Plan(
            name="Free",
            price=0,
            storage_limit_bytes=1024,
            duration_days=0,
            description="Free test plan",
        )
        self.starter_plan = Plan(
            name="Starter",
            price=1,
            storage_limit_bytes=4096,
            duration_days=30,
            description="Starter test plan",
        )
        self.session.add_all([self.user, self.free_plan, self.starter_plan])
        self.session.commit()

    def tearDown(self):
        self.session.close()
        Base.metadata.drop_all(self.engine)
        self.engine.dispose()

    def add_subscription(self, plan, end_date=None):
        subscription = Subscription(
            user_id=self.user.user_id,
            plan_id=plan.id,
            status="ACTIVE",
            start_date=datetime.utcnow(),
            end_date=end_date,
        )
        self.session.add(subscription)
        self.session.commit()
        return subscription

    def add_file(self, size_bytes, deleted_at=None):
        file_record = FileModel(
            user_id=self.user.user_id,
            file_name="test.txt",
            object_key=str(uuid.uuid4()),
            size_bytes=size_bytes,
            deleted_at=deleted_at,
        )
        self.session.add(file_record)
        self.session.commit()
        return file_record

    def test_free_plan_is_default_when_no_subscription_is_active(self):
        plan = get_current_plan(self.session, self.user.user_id)
        usage = get_storage_usage(self.session, self.user)
        quota = get_my_quota(self.user, self.session)

        self.assertEqual(plan.name, "Free")
        self.assertEqual(usage["data"]["quota_bytes"], self.free_plan.storage_limit_bytes)
        self.assertEqual(usage["data"]["plan_name"], "Free")
        self.assertEqual(quota["quota_bytes"], self.free_plan.storage_limit_bytes)

    def test_active_paid_plan_sets_the_usage_limit(self):
        self.add_subscription(
            self.starter_plan,
            end_date=datetime.utcnow() + timedelta(days=30),
        )

        usage = get_storage_usage(self.session, self.user)
        quota = get_my_quota(self.user, self.session)

        self.assertEqual(usage["data"]["quota_bytes"], self.starter_plan.storage_limit_bytes)
        self.assertEqual(usage["data"]["plan_name"], "Starter")
        self.assertEqual(quota["quota_bytes"], self.starter_plan.storage_limit_bytes)

    def test_expired_paid_plan_uses_free_limit_without_removing_files(self):
        subscription = self.add_subscription(
            self.starter_plan,
            end_date=datetime.utcnow() - timedelta(seconds=1),
        )
        file_record = self.add_file(self.free_plan.storage_limit_bytes + 1)

        usage = get_storage_usage(self.session, self.user)

        self.assertEqual(usage["data"]["plan_name"], "Free")
        self.assertEqual(usage["data"]["remaining_bytes"], 0)
        self.assertEqual(self.session.get(Subscription, subscription.id).status, "EXPIRED")
        self.assertIsNotNone(self.session.get(FileModel, file_record.file_id))

    def test_upload_over_the_active_plan_limit_is_rejected_before_storage(self):
        self.add_subscription(
            self.starter_plan,
            end_date=datetime.utcnow() + timedelta(days=30),
        )
        self.add_file(self.starter_plan.storage_limit_bytes - 1)
        upload = UploadFile(filename="too-large.txt", file=BytesIO(b"too big"))

        with patch("app.api.files.silo_client.put_object") as put_object:
            with self.assertRaises(HTTPException) as error:
                upload_file(upload, self.session, self.user)

        self.assertEqual(error.exception.status_code, 413)
        self.assertEqual(error.exception.detail["plan_name"], "Starter")
        put_object.assert_not_called()

    def test_paid_plan_allows_upload_above_the_free_limit(self):
        self.add_subscription(
            self.starter_plan,
            end_date=datetime.utcnow() + timedelta(days=30),
        )
        self.add_file(self.free_plan.storage_limit_bytes + 1)
        upload = UploadFile(filename="within-starter-limit.txt", file=BytesIO(b"ok"))

        with patch("app.api.files.silo_client.put_object") as put_object:
            result = upload_file(upload, self.session, self.user)

        self.assertEqual(result["data"]["size_bytes"], 2)
        put_object.assert_called_once()

    def test_deleted_files_do_not_use_plan_storage(self):
        self.add_file(
            self.starter_plan.storage_limit_bytes,
            deleted_at=datetime.utcnow(),
        )

        self.assertEqual(get_used_storage_bytes(self.session, self.user.user_id), 0)


if __name__ == "__main__":
    unittest.main()
