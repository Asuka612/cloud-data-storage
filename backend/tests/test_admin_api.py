import json
import unittest
from datetime import datetime, timedelta
from decimal import Decimal
from unittest.mock import patch
from urllib.parse import urlencode

import anyio
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models.audit_log  # noqa: F401
import app.models.billing  # noqa: F401
import app.models.file  # noqa: F401
import app.models.plan  # noqa: F401
import app.models.user  # noqa: F401
from app.core.security import create_access_token, hash_password, verify_password
from app.database.connection import Base, get_db
from app.main import app
from app.models.billing import Invoice, Payment, Subscription
from app.models.file import File as FileModel
from app.models.plan import Plan
from app.models.user import User


def asgi_request(
    method: str,
    path: str,
    *,
    headers: dict[str, str] | None = None,
    query: dict[str, object] | None = None,
    json_body: dict | None = None,
) -> tuple[int, dict | list | str]:
    """Gọi trực tiếp FastAPI ASGI app mà không cần chạy socket hay cài httpx."""
    body_bytes = b""
    req_headers: list[tuple[bytes, bytes]] = []

    if headers:
        for k, v in headers.items():
            req_headers.append((k.lower().encode("latin-1"), v.encode("latin-1")))

    if json_body is not None:
        body_bytes = json.dumps(json_body).encode("utf-8")
        req_headers.append((b"content-type", b"application/json"))
        req_headers.append((b"content-length", str(len(body_bytes)).encode("latin-1")))

    query_string = urlencode(
        {k: v for k, v in (query or {}).items() if v is not None}
    ).encode("latin-1")

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method.upper(),
        "scheme": "http",
        "path": path,
        "raw_path": path.encode("latin-1"),
        "query_string": query_string,
        "headers": req_headers,
        "client": ("127.0.0.1", 12345),
        "server": ("testserver", 80),
    }

    status_code = 500
    response_chunks: list[bytes] = []
    body_sent = False

    async def receive():
        nonlocal body_sent
        if not body_sent:
            body_sent = True
            return {"type": "http.request", "body": body_bytes, "more_body": False}
        return {"type": "http.disconnect"}

    async def send(message):
        nonlocal status_code
        if message["type"] == "http.response.start":
            status_code = message["status"]
        elif message["type"] == "http.response.body":
            response_chunks.append(message.get("body", b""))

    anyio.run(app, scope, receive, send)

    raw = b"".join(response_chunks).decode("utf-8")
    try:
        return status_code, json.loads(raw) if raw else ""
    except json.JSONDecodeError:
        return status_code, raw


class AdminBackendTestCase(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(bind=self.engine)
        self.SessionTesting = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine,
        )

        def override_get_db():
            db = self.SessionTesting()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db

        # Seed users, plans, files, subscriptions, invoices, payments
        db = self.SessionTesting()
        try:
            self.admin = User(
                username="Admin One",
                email="admin@cloudvault.vn",
                password_hash=hash_password("Admin@12345"),
                role="admin",
                status="active",
            )
            self.member = User(
                username="Nguyen Van A",
                email="member@cloudvault.vn",
                password_hash=hash_password("Member@12345"),
                role="user",
                status="active",
            )
            self.locked_member = User(
                username="Locked User",
                email="locked@cloudvault.vn",
                password_hash=hash_password("Locked@12345"),
                role="user",
                status="locked",
            )
            db.add_all([self.admin, self.member, self.locked_member])
            db.flush()

            self.free_plan = Plan(
                plan_name="Free",
                description="Gói miễn phí",
                storage_quota_bytes=1 * 1024 ** 3,
                price=Decimal("0.00"),
                billing_cycle="free",
                is_default=True,
                is_active=True,
            )
            self.pro_plan = Plan(
                plan_name="Pro",
                description="Gói 50 GB",
                storage_quota_bytes=50 * 1024 ** 3,
                price=Decimal("149000.00"),
                billing_cycle="monthly",
                is_active=True,
            )
            db.add_all([self.free_plan, self.pro_plan])
            db.flush()

            self.file1 = FileModel(
                user_id=self.member.user_id,
                file_name="report.pdf",
                object_key="obj-report-1",
                mime_type="application/pdf",
                size_bytes=2 * 1024 * 1024,
                checksum="abc123",
            )
            self.file_deleted = FileModel(
                user_id=self.member.user_id,
                file_name="old.zip",
                object_key="obj-old-1",
                mime_type="application/zip",
                size_bytes=5 * 1024 * 1024,
                checksum="def456",
                deleted_at=datetime.utcnow(),
            )
            db.add_all([self.file1, self.file_deleted])
            db.flush()

            self.sub_pro = Subscription(
                user_id=self.member.user_id,
                plan_id=self.pro_plan.plan_id,
                start_at=datetime.utcnow() - timedelta(days=5),
                end_at=datetime.utcnow() + timedelta(days=25),
                status="active",
            )
            db.add(self.sub_pro)
            db.flush()

            self.inv_paid = Invoice(
                subscription_id=self.sub_pro.subscription_id,
                invoice_number="INV-2026-0001",
                amount=Decimal("149000.00"),
                issued_at=datetime(2026, 11, 15, 10, 0, 0),
                due_at=datetime(2026, 11, 20, 10, 0, 0),
                status="paid",
            )
            self.inv_pending = Invoice(
                subscription_id=self.sub_pro.subscription_id,
                invoice_number="INV-2026-0002",
                amount=Decimal("149000.00"),
                issued_at=datetime(2026, 12, 15, 10, 0, 0),
                due_at=datetime(2026, 12, 20, 10, 0, 0),
                status="pending",
            )
            db.add_all([self.inv_paid, self.inv_pending])
            db.flush()

            self.pay_ok = Payment(
                invoice_id=self.inv_paid.invoice_id,
                transaction_reference="TXN-OK-001",
                payment_method="vnpay",
                amount=Decimal("149000.00"),
                status="succeeded",
                paid_at=datetime(2026, 11, 15, 10, 5, 0),
                created_at=datetime(2026, 11, 15, 10, 0, 0),
            )
            self.pay_failed = Payment(
                invoice_id=self.inv_pending.invoice_id,
                transaction_reference="TXN-FAIL-001",
                payment_method="momo",
                amount=Decimal("149000.00"),
                status="failed",
                paid_at=None,
                created_at=datetime(2026, 12, 15, 10, 5, 0),
            )
            db.add_all([self.pay_ok, self.pay_failed])
            db.commit()

            self.admin_id = self.admin.user_id
            self.member_id = self.member.user_id
            self.locked_member_id = self.locked_member.user_id
            self.free_plan_id = self.free_plan.plan_id
            self.pro_plan_id = self.pro_plan.plan_id
            self.inv_paid_id = self.inv_paid.invoice_id
            self.pay_ok_id = self.pay_ok.payment_id
        finally:
            db.close()

        self.admin_headers = {
            "Authorization": f"Bearer {create_access_token(self.admin_id, 'admin')}"
        }
        self.member_headers = {
            "Authorization": f"Bearer {create_access_token(self.member_id, 'user')}"
        }

    def tearDown(self):
        app.dependency_overrides.clear()
        self.engine.dispose()

    def test_non_admin_forbidden(self):
        status_code, _ = asgi_request("GET", "/api/admin/users", headers=self.member_headers)
        self.assertEqual(status_code, 403)

        status_code, _ = asgi_request("GET", "/api/admin/stats")
        self.assertEqual(status_code, 401)

    def test_user_management_endpoints(self):
        # List + search + filter
        code, data = asgi_request(
            "GET",
            "/api/admin/users",
            headers=self.admin_headers,
            query={"search": "Nguyen", "role": "user", "status": "active"},
        )
        self.assertEqual(code, 200)
        self.assertEqual(data["total"], 1)
        item = data["items"][0]
        self.assertEqual(item["email"], "member@cloudvault.vn")
        self.assertEqual(item["file_count"], 1)
        self.assertEqual(item["used_bytes"], 2 * 1024 * 1024)
        self.assertEqual(item["quota_bytes"], 50 * 1024 ** 3)
        self.assertEqual(item["active_plan_name"], "Pro")

        # User detail
        code, detail = asgi_request(
            "GET",
            f"/api/admin/users/{self.member_id}",
            headers=self.admin_headers,
        )
        self.assertEqual(code, 200)
        self.assertEqual(detail["file_count"], 1)
        self.assertEqual(detail["active_subscription"]["plan_name"], "Pro")
        self.assertEqual(len(detail["recent_files"]), 1)
        self.assertEqual(detail["recent_files"][0]["file_name"], "report.pdf")

        # Dynamic quota reflected in /api/users/me/quota and /api/storage/usage
        code, quota = asgi_request("GET", "/api/users/me/quota", headers=self.member_headers)
        self.assertEqual(code, 200)
        self.assertEqual(quota["quota_bytes"], 50 * 1024 ** 3)

        # Cannot self-lock or self-demote
        code, _ = asgi_request(
            "PATCH",
            f"/api/admin/users/{self.admin_id}/status",
            headers=self.admin_headers,
            json_body={"status": "locked"},
        )
        self.assertEqual(code, 400)

        code, _ = asgi_request(
            "PATCH",
            f"/api/admin/users/{self.admin_id}/role",
            headers=self.admin_headers,
            json_body={"role": "user"},
        )
        self.assertEqual(code, 400)

        # Lock and unlock member
        code, updated = asgi_request(
            "PATCH",
            f"/api/admin/users/{self.member_id}/status",
            headers=self.admin_headers,
            json_body={"status": "locked"},
        )
        self.assertEqual(code, 200)
        self.assertEqual(updated["status"], "locked")

        code, updated = asgi_request(
            "PATCH",
            f"/api/admin/users/{self.member_id}/status",
            headers=self.admin_headers,
            json_body={"status": "active"},
        )
        self.assertEqual(code, 200)
        self.assertEqual(updated["status"], "active")

        # Reset password
        code, res = asgi_request(
            "POST",
            f"/api/admin/users/{self.member_id}/reset-password",
            headers=self.admin_headers,
            json_body={"new_password": "NewPassword@2026"},
        )
        self.assertEqual(code, 200)

        db = self.SessionTesting()
        try:
            refreshed = db.get(User, self.member_id)
            self.assertTrue(verify_password("NewPassword@2026", refreshed.password_hash))
        finally:
            db.close()

    def test_plan_management_endpoints(self):
        # List plans
        code, data = asgi_request("GET", "/api/admin/plans", headers=self.admin_headers)
        self.assertEqual(code, 200)
        self.assertEqual(data["total"], 2)
        pro = next(p for p in data["items"] if p["plan_name"] == "Pro")
        self.assertEqual(pro["subscriber_count"], 1)

        # Create plan
        code, created = asgi_request(
            "POST",
            "/api/admin/plans",
            headers=self.admin_headers,
            json_body={
                "plan_name": "Enterprise",
                "description": "Gói doanh nghiệp 200 GB",
                "storage_quota_bytes": 200 * 1024 ** 3,
                "price": "499000.00",
                "billing_cycle": "monthly",
                "is_active": True,
            },
        )
        self.assertEqual(code, 201)
        ent_id = created["plan_id"]
        self.assertEqual(created["plan_name"], "Enterprise")

        # Duplicate plan name -> 409
        code, _ = asgi_request(
            "POST",
            "/api/admin/plans",
            headers=self.admin_headers,
            json_body={
                "plan_name": "Enterprise",
                "storage_quota_bytes": 100 * 1024 ** 3,
                "price": "399000.00",
                "billing_cycle": "monthly",
            },
        )
        self.assertEqual(code, 409)

        # Update plan
        code, updated = asgi_request(
            "PATCH",
            f"/api/admin/plans/{ent_id}",
            headers=self.admin_headers,
            json_body={"price": "599000.00", "billing_cycle": "yearly"},
        )
        self.assertEqual(code, 200)
        self.assertEqual(Decimal(str(updated["price"])), Decimal("599000.00"))
        self.assertEqual(updated["billing_cycle"], "yearly")

        # Deactivate plan
        code, toggled = asgi_request(
            "PATCH",
            f"/api/admin/plans/{ent_id}/status",
            headers=self.admin_headers,
            json_body={"is_active": False},
        )
        self.assertEqual(code, 200)
        self.assertFalse(toggled["is_active"])

        # Cannot deactivate or delete default plan -> 400
        code, err = asgi_request(
            "PATCH",
            f"/api/admin/plans/{self.free_plan_id}/status",
            headers=self.admin_headers,
            json_body={"is_active": False},
        )
        self.assertEqual(code, 400)
        self.assertIn("mặc định", err["detail"])

        code, err = asgi_request(
            "DELETE",
            f"/api/admin/plans/{self.free_plan_id}",
            headers=self.admin_headers,
        )
        self.assertEqual(code, 400)
        self.assertIn("mặc định", err["detail"])

        # Updating default plan via PATCH forces price=0, billing_cycle='free', is_active=True
        code, forced_free = asgi_request(
            "PATCH",
            f"/api/admin/plans/{self.free_plan_id}",
            headers=self.admin_headers,
            json_body={
                "description": "Gói miễn phí cập nhật",
                "price": "99000.00",
                "billing_cycle": "monthly",
                "is_active": False,
            },
        )
        self.assertEqual(code, 200)
        self.assertEqual(Decimal(str(forced_free["price"])), Decimal("0.00"))
        self.assertEqual(forced_free["billing_cycle"], "free")
        self.assertTrue(forced_free["is_active"])
        self.assertEqual(forced_free["description"], "Gói miễn phí cập nhật")

        # Check quota-impact when reducing Pro below member's 2 MB used_bytes
        code, impact = asgi_request(
            "GET",
            f"/api/admin/plans/{self.pro_plan_id}/quota-impact",
            headers=self.admin_headers,
            query={"new_storage_quota_bytes": 1 * 1024 * 1024},
        )
        self.assertEqual(code, 200)
        self.assertEqual(impact["affected_users_count"], 1)

        code, impact_ok = asgi_request(
            "GET",
            f"/api/admin/plans/{self.pro_plan_id}/quota-impact",
            headers=self.admin_headers,
            query={"new_storage_quota_bytes": 10 * 1024 * 1024},
        )
        self.assertEqual(code, 200)
        self.assertEqual(impact_ok["affected_users_count"], 0)

        # Deactivating Pro keeps active subscriber's quota intact
        code, _ = asgi_request(
            "PATCH",
            f"/api/admin/plans/{self.pro_plan_id}/status",
            headers=self.admin_headers,
            json_body={"is_active": False},
        )
        self.assertEqual(code, 200)
        code, quota = asgi_request("GET", "/api/users/me/quota", headers=self.member_headers)
        self.assertEqual(code, 200)
        self.assertEqual(quota["quota_bytes"], 50 * 1024 ** 3)
        # Re-activate Pro
        code, _ = asgi_request(
            "PATCH",
            f"/api/admin/plans/{self.pro_plan_id}/status",
            headers=self.admin_headers,
            json_body={"is_active": True},
        )
        self.assertEqual(code, 200)

        # Cannot delete plan with active subscribers -> 409
        code, _ = asgi_request(
            "DELETE",
            f"/api/admin/plans/{self.pro_plan_id}",
            headers=self.admin_headers,
        )
        self.assertEqual(code, 409)

        # Plan with 0 active subscribers but historical subscription/invoice -> Soft Delete
        db = self.SessionTesting()
        try:
            sub = db.query(Subscription).filter(Subscription.plan_id == self.pro_plan_id).first()
            sub.status = "expired"
            db.commit()
        finally:
            db.close()

        code, soft_res = asgi_request(
            "DELETE",
            f"/api/admin/plans/{self.pro_plan_id}",
            headers=self.admin_headers,
        )
        self.assertEqual(code, 200)
        self.assertTrue(soft_res["soft_deleted"])

        # Soft-deleted plan is hidden from GET /api/admin/plans, but historical invoice still works!
        code, remaining = asgi_request("GET", "/api/admin/plans", headers=self.admin_headers)
        self.assertEqual(code, 200)
        self.assertNotIn(self.pro_plan_id, [p["plan_id"] for p in remaining["items"]])

        code, inv_detail = asgi_request(
            "GET",
            f"/api/admin/invoices/{self.inv_paid_id}",
            headers=self.admin_headers,
        )
        self.assertEqual(code, 200)
        self.assertEqual(inv_detail["plan_name"], "Pro")

        # Can hard-delete unused plan with no references -> 200 (soft_deleted=False)
        code, hard_res = asgi_request(
            "DELETE",
            f"/api/admin/plans/{ent_id}",
            headers=self.admin_headers,
        )
        self.assertEqual(code, 200)
        self.assertFalse(hard_res["soft_deleted"])

    def test_billing_and_revenue_endpoints(self):
        # Subscriptions
        code, subs = asgi_request(
            "GET",
            "/api/admin/subscriptions",
            headers=self.admin_headers,
            query={"status": "active"},
        )
        self.assertEqual(code, 200)
        self.assertEqual(subs["total"], 1)
        self.assertEqual(subs["items"][0]["plan_name"], "Pro")

        # Invoices list + filter
        code, invs = asgi_request(
            "GET",
            "/api/admin/invoices",
            headers=self.admin_headers,
            query={"search": "INV-2026-0001"},
        )
        self.assertEqual(code, 200)
        self.assertEqual(invs["total"], 1)
        self.assertEqual(invs["items"][0]["status"], "paid")

        # Invoice detail
        code, inv_detail = asgi_request(
            "GET",
            f"/api/admin/invoices/{self.inv_paid_id}",
            headers=self.admin_headers,
        )
        self.assertEqual(code, 200)
        self.assertEqual(len(inv_detail["payments"]), 1)
        self.assertEqual(inv_detail["payments"][0]["transaction_reference"], "TXN-OK-001")

        # Payments list + detail
        code, pays = asgi_request(
            "GET",
            "/api/admin/payments",
            headers=self.admin_headers,
            query={"status": "succeeded"},
        )
        self.assertEqual(code, 200)
        self.assertEqual(pays["total"], 1)

        code, pay_detail = asgi_request(
            "GET",
            f"/api/admin/payments/{self.pay_ok_id}",
            headers=self.admin_headers,
        )
        self.assertEqual(code, 200)
        self.assertEqual(pay_detail["invoice_number"], "INV-2026-0001")

        # Revenue summary
        code, rev = asgi_request("GET", "/api/admin/revenue", headers=self.admin_headers)
        self.assertEqual(code, 200)
        self.assertEqual(Decimal(str(rev["total_revenue"])), Decimal("149000.00"))
        self.assertEqual(rev["total_succeeded_payments"], 1)
        self.assertEqual(rev["total_failed_payments"], 1)
        self.assertEqual(rev["total_paid_invoices"], 1)
        self.assertEqual(rev["total_pending_invoices"], 1)
        self.assertEqual(len(rev["by_plan"]), 1)
        self.assertEqual(rev["by_plan"][0]["plan_name"], "Pro")
        self.assertEqual(rev["by_month"], [
            {"month": "2026-11", "total_revenue": "149000.00", "payment_count": 1}
        ])

    def test_stats_health_and_audit_logs(self):
        # Trigger an auditable admin action first
        asgi_request(
            "PATCH",
            f"/api/admin/users/{self.member_id}/status",
            headers=self.admin_headers,
            json_body={"status": "locked"},
        )

        # Stats
        code, stats = asgi_request("GET", "/api/admin/stats", headers=self.admin_headers)
        self.assertEqual(code, 200)
        self.assertEqual(stats["total_users"], 3)
        self.assertEqual(stats["active_users"], 1)
        self.assertEqual(stats["locked_users"], 2)
        self.assertEqual(stats["admin_count"], 1)
        self.assertEqual(stats["total_files"], 1)
        self.assertEqual(stats["total_used_bytes"], 2 * 1024 * 1024)
        self.assertEqual(stats["total_plans"], 2)
        self.assertEqual(stats["active_subscriptions"], 1)
        self.assertEqual(Decimal(str(stats["total_revenue"])), Decimal("149000.00"))
        self.assertEqual(len(stats["top_storage_users"]), 1)

        # Audit logs
        code, logs = asgi_request(
            "GET",
            "/api/admin/audit-logs",
            headers=self.admin_headers,
            query={"resource_type": "user"},
        )
        self.assertEqual(code, 200)
        self.assertEqual(logs["total"], 1)
        self.assertEqual(logs["items"][0]["action"], "admin.user.status_updated")
        self.assertEqual(logs["items"][0]["actor_email"], "admin@cloudvault.vn")

        # System health - both healthy
        with (
            patch("app.services.monitoring_service.check_database_connection", return_value=None),
            patch("app.services.monitoring_service.check_storage_connection", return_value="Connected to Silo."),
        ):
            code, health = asgi_request(
                "GET", "/api/admin/system/health", headers=self.admin_headers
            )
            self.assertEqual(code, 200)
            self.assertEqual(health["status"], "healthy")
            self.assertEqual(health["database"]["status"], "ok")
            self.assertEqual(health["storage"]["status"], "ok")

        # System health - storage degraded
        with (
            patch("app.services.monitoring_service.check_database_connection", return_value=None),
            patch(
                "app.services.monitoring_service.check_storage_connection",
                side_effect=RuntimeError("Silo unreachable"),
            ),
        ):
            code, health = asgi_request(
                "GET", "/api/admin/system/health", headers=self.admin_headers
            )
            self.assertEqual(code, 200)
            self.assertEqual(health["status"], "degraded")
            self.assertEqual(health["database"]["status"], "ok")
            self.assertEqual(health["storage"]["status"], "error")

    def test_edge_cases_and_auth_audit_logs(self):
        # 404 on unknown IDs
        for path in [
            "/api/admin/users/does-not-exist",
            "/api/admin/plans/does-not-exist",
            "/api/admin/invoices/does-not-exist",
            "/api/admin/payments/does-not-exist",
        ]:
            code, _ = asgi_request("GET", path, headers=self.admin_headers)
            self.assertEqual(code, 404, f"Expected 404 for {path}")

        # Auth login / failed login audit logs never store password
        code, _ = asgi_request(
            "POST",
            "/api/auth/login",
            json_body={"email": "member@cloudvault.vn", "password": "WrongPassword!"},
        )
        self.assertEqual(code, 401)

        code, _ = asgi_request(
            "POST",
            "/api/auth/login",
            json_body={"email": "member@cloudvault.vn", "password": "Member@12345"},
        )
        self.assertEqual(code, 200)

        code, logs = asgi_request(
            "GET",
            "/api/admin/audit-logs",
            headers=self.admin_headers,
            query={"resource_type": "auth"},
        )
        self.assertEqual(code, 200)
        actions = {item["action"] for item in logs["items"]}
        self.assertIn("auth.login_failed", actions)
        self.assertIn("auth.login", actions)
        for item in logs["items"]:
            self.assertNotIn("Member@12345", item.get("detail") or "")
            self.assertNotIn("WrongPassword!", item.get("detail") or "")

        # Promote member to admin, then demote back (2 admins -> 1 admin)
        code, promoted = asgi_request(
            "PATCH",
            f"/api/admin/users/{self.member_id}/role",
            headers=self.admin_headers,
            json_body={"role": "admin"},
        )
        self.assertEqual(code, 200)
        self.assertEqual(promoted["role"], "admin")

        code, demoted = asgi_request(
            "PATCH",
            f"/api/admin/users/{self.member_id}/role",
            headers=self.admin_headers,
            json_body={"role": "user"},
        )
        self.assertEqual(code, 200)
        self.assertEqual(demoted["role"], "user")

        # Registering a new user auto-assigns the default Free plan
        code, new_user = asgi_request(
            "POST",
            "/api/auth/register",
            json_body={
                "username": "New Auto Free",
                "email": "autofree@cloudvault.vn",
                "password": "Password@123",
                "confirm_password": "Password@123",
            },
        )
        self.assertEqual(code, 201)
        code, detail = asgi_request(
            "GET",
            f"/api/admin/users/{new_user['user_id']}",
            headers=self.admin_headers,
        )
        self.assertEqual(code, 200)
        self.assertIsNotNone(detail["active_subscription"])
        self.assertEqual(detail["active_subscription"]["plan_name"], "Free")

        # Admin can switch that user's plan to Pro
        code, assigned = asgi_request(
            "PATCH",
            f"/api/admin/users/{new_user['user_id']}/plan",
            headers=self.admin_headers,
            json_body={"plan_id": self.pro_plan_id},
        )
        self.assertEqual(code, 200)
        self.assertEqual(assigned["plan_name"], "Pro")


if __name__ == "__main__":
    unittest.main()
