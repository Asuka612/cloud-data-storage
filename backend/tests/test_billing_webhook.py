import hashlib
import hmac
import json
import os
import time
import unittest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

os.environ.setdefault("JWT_SECRET", "test-only-jwt-key")
os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("CLOUDPAY_BASE_URL", "https://gateway.example.edu")
os.environ.setdefault("CLOUDPAY_API_SECRET", "test-api-secret")
os.environ.setdefault("CLOUDPAY_WEBHOOK_SECRET", "test-webhook-secret")
os.environ.setdefault("BACKEND_PUBLIC_URL", "https://api.example.edu")
os.environ.setdefault("FRONTEND_PUBLIC_URL", "https://cloudvault.example.edu")

from app.database.connection import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models.billing import Invoice, PaymentEvent, Plan, Subscription, Transaction  # noqa: E402
from app.models.user import User  # noqa: E402
from app.core.config import DEFAULT_STORAGE_QUOTA_BYTES  # noqa: E402
from app.services.billing_service import get_active_quota_bytes, seed_default_plans  # noqa: E402
from app.core.security import create_access_token  # noqa: E402


class BillingWebhookTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(self.engine)
        self.SessionLocal = sessionmaker(
            bind=self.engine, expire_on_commit=False, class_=Session
        )

        def override_get_db():
            db = self.SessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(app)
        with self.SessionLocal() as db:
            seed_default_plans(db)
            plan = db.query(Plan).filter_by(plan_code="pro").one()
            user = User(
                username="Billing Tester",
                email="billing-test@example.invalid",
                password_hash="not-used",
                role="user",
                status="active",
            )
            db.add(user)
            db.flush()
            subscription = Subscription(
                user_id=user.user_id,
                plan_id=plan.plan_id,
                status="PENDING",
                storage_limit_bytes=50_000,
                billing_days=30,
            )
            db.add(subscription)
            db.flush()
            invoice = Invoice(
                user_id=user.user_id,
                subscription_id=subscription.subscription_id,
                amount=49_000,
                currency="VND",
                status="UNPAID",
                due_at=datetime.utcnow() + timedelta(days=1),
            )
            db.add(invoice)
            db.flush()
            transaction = Transaction(
                invoice_id=invoice.invoice_id,
                provider="cloudpay",
                provider_session_id="session-test-1",
                idempotency_key=f"{user.user_id}:test-key",
                amount=invoice.amount,
                currency=invoice.currency,
                status="PENDING",
            )
            db.add(transaction)
            db.commit()
            self.invoice_id = invoice.invoice_id
            self.subscription_id = subscription.subscription_id
            self.user_id = user.user_id

    def tearDown(self):
        app.dependency_overrides.pop(get_db, None)
        self.engine.dispose()

    def _post_webhook(self, amount=49_000, signature_override=None):
        payload = {
            "event_id": "evt-test-1",
            "event_type": "payment.succeeded",
            "session_id": "session-test-1",
            "order_ref": self.invoice_id,
            "amount": amount,
            "currency": "VND",
            "provider_txn_id": "txn-test-1",
            "status": "succeeded",
        }
        raw_body = json.dumps(payload, separators=(",", ":")).encode()
        timestamp = str(int(time.time()))
        signature = hmac.new(
            os.environ["CLOUDPAY_WEBHOOK_SECRET"].encode(),
            timestamp.encode() + b"." + raw_body,
            hashlib.sha256,
        ).hexdigest()
        return self.client.post(
            "/api/billing/webhook/cloudpay",
            content=raw_body,
            headers={
                "X-CloudPay-Timestamp": timestamp,
                "X-CloudPay-Signature": signature_override or signature,
                "Content-Type": "application/json",
            },
        )

    def test_success_is_atomic_and_duplicate_does_not_reactivate_quota(self):
        response = self._post_webhook()
        self.assertEqual(response.status_code, 200)
        duplicate = self._post_webhook()
        self.assertEqual(duplicate.status_code, 200)
        self.assertEqual(duplicate.json()["status"], "duplicate")

        with self.SessionLocal() as db:
            invoice = db.get(Invoice, self.invoice_id)
            subscription = db.get(Subscription, self.subscription_id)
            event = db.query(PaymentEvent).one()
            self.assertEqual(invoice.status, "PAID")
            self.assertEqual(subscription.status, "ACTIVE")
            self.assertEqual(get_active_quota_bytes(db, self.user_id), 50_000)
            self.assertEqual(event.process_status, "IGNORED_DUPLICATE")

    def test_invalid_signature_is_rejected_and_audited(self):
        response = self._post_webhook(signature_override="invalid")
        self.assertEqual(response.status_code, 401)
        with self.SessionLocal() as db:
            event = db.query(PaymentEvent).one()
            self.assertFalse(event.signature_valid)
            self.assertEqual(event.process_status, "REJECTED_SIGNATURE")

    def test_amount_mismatch_is_rejected_and_audited(self):
        response = self._post_webhook(amount=1)
        self.assertEqual(response.status_code, 400)
        with self.SessionLocal() as db:
            event = db.query(PaymentEvent).one()
            self.assertTrue(event.signature_valid)
            self.assertEqual(event.process_status, "REJECTED_MISMATCH")

    def test_expired_subscription_is_marked_and_uses_default_quota(self):
        with self.SessionLocal() as db:
            subscription = db.get(Subscription, self.subscription_id)
            subscription.status = "ACTIVE"
            subscription.end_date = datetime.utcnow() - timedelta(seconds=1)
            db.commit()

            self.assertEqual(
                get_active_quota_bytes(db, self.user_id),
                DEFAULT_STORAGE_QUOTA_BYTES,
            )
            self.assertEqual(subscription.status, "EXPIRED")
            seed_default_plans(db)
            self.assertEqual(db.query(Plan).count(), 3)

    def test_checkout_requires_auth_and_reuses_idempotency_key(self):
        plans = self.client.get("/api/billing/plans")
        self.assertEqual(plans.status_code, 200)
        self.assertEqual(len(plans.json()["items"]), 3)

        unauthorized = self.client.post(
            "/api/billing/checkout", json={"plan_code": "pro"}
        )
        self.assertEqual(unauthorized.status_code, 401)

        provider = Mock()
        provider.create_session.return_value = {
            "session_id": "session-created",
            "checkout_url": "https://payments.example.edu/checkout/session-created",
        }
        token = create_access_token(self.user_id, "user")
        headers = {
            "Authorization": f"Bearer {token}",
            "Idempotency-Key": "checkout-once",
        }
        with patch("app.api.billing.get_payment_provider", return_value=provider):
            first = self.client.post(
                "/api/billing/checkout",
                json={"plan_code": "pro"},
                headers=headers,
            )
            second = self.client.post(
                "/api/billing/checkout",
                json={"plan_code": "pro"},
                headers=headers,
            )

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(first.json()["invoice_id"], second.json()["invoice_id"])
        provider.create_session.assert_called_once()

    def test_free_plan_activates_without_creating_gateway_session(self):
        token = create_access_token(self.user_id, "user")
        provider_factory = Mock()
        headers = {
            "Authorization": f"Bearer {token}",
            "Idempotency-Key": "free-plan-once",
        }

        with patch(
            "app.api.billing.get_payment_provider", provider_factory
        ):
            response = self.client.post(
                "/api/billing/checkout",
                json={"plan_code": "free"},
                headers=headers,
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "PAID")
        self.assertIsNone(response.json()["checkout_url"])
        provider_factory.assert_not_called()

        with self.SessionLocal() as db:
            invoice = db.get(Invoice, response.json()["invoice_id"])
            subscription = db.get(Subscription, invoice.subscription_id)
            transaction = (
                db.query(Transaction)
                .filter(Transaction.invoice_id == invoice.invoice_id)
                .one()
            )
            self.assertEqual(invoice.amount, 0)
            self.assertEqual(subscription.status, "ACTIVE")
            self.assertEqual(transaction.status, "SUCCESS")

    def test_admin_billing_requires_admin_role(self):
        user_token = create_access_token(self.user_id, "user")
        self.assertEqual(
            self.client.get(
                "/api/admin/billing/summary",
                headers={"Authorization": f"Bearer {user_token}"},
            ).status_code,
            403,
        )

        with self.SessionLocal() as db:
            user = db.get(User, self.user_id)
            user.role = "admin"
            db.commit()

        admin_token = create_access_token(self.user_id, "admin")
        response = self.client.get(
            "/api/admin/billing/summary",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        self.assertEqual(response.status_code, 200)
