import os
import unittest
import uuid
from decimal import Decimal


os.environ.setdefault("JWT_SECRET", "test-only-secret-for-unit-tests")

from fastapi import HTTPException  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.api.billing import (  # noqa: E402
    cancel_checkout,
    create_subscription,
    get_my_subscription,
    list_my_invoices,
    list_my_transactions,
    make_mock_payment,
)
from app.database.connection import Base  # noqa: E402
from app.models.billing import Invoice, PaymentTransaction, Plan, Subscription  # noqa: E402
from app.models.user import User  # noqa: E402
from app.schemas.billing import CreateSubscriptionRequest, MockPaymentRequest  # noqa: E402


class BillingFlowTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(self.engine)
        self.session = sessionmaker(bind=self.engine)()

        self.user = self.create_user("billing-owner")
        self.other_user = self.create_user("other-user")
        self.free_plan = Plan(
            name="Free",
            price=Decimal("0"),
            storage_limit_bytes=1024,
            duration_days=0,
            description="Free test plan",
        )
        self.starter_plan = Plan(
            name="Starter",
            price=Decimal("29000"),
            storage_limit_bytes=10 * 1024,
            duration_days=30,
            description="Starter test plan",
        )
        self.pro_plan = Plan(
            name="Pro",
            price=Decimal("59000"),
            storage_limit_bytes=20 * 1024,
            duration_days=30,
            description="Pro test plan",
        )
        self.session.add_all([
            self.user,
            self.other_user,
            self.free_plan,
            self.starter_plan,
            self.pro_plan,
        ])
        self.session.commit()

    def tearDown(self):
        self.session.close()
        Base.metadata.drop_all(self.engine)
        self.engine.dispose()

    def create_user(self, username):
        return User(
            username=username,
            email=f"{username}-{uuid.uuid4()}@example.com",
            password_hash="test-hash",
            role="user",
            status="active",
        )

    def start_starter_checkout(self, user=None):
        return create_subscription(
            CreateSubscriptionRequest(plan_id=self.starter_plan.id),
            user or self.user,
            self.session,
        )

    def make_payment(self, invoice_id, result, user=None):
        return make_mock_payment(
            invoice_id,
            MockPaymentRequest(result=result),
            user or self.user,
            self.session,
        )

    def test_failure_is_recorded_and_new_checkout_can_succeed(self):
        free = create_subscription(
            CreateSubscriptionRequest(plan_id=self.free_plan.id),
            self.user,
            self.session,
        )
        checkout = self.start_starter_checkout()
        invoice_id = checkout["invoice"].id

        self.assertIsNone(free["invoice"])
        self.assertEqual(free["subscription"].status, "ACTIVE")
        self.assertEqual(checkout["subscription"].status, "PENDING")
        self.assertEqual(checkout["invoice"].status, "UNPAID")

        failed = self.make_payment(invoice_id, "failed")

        self.assertEqual(failed["transaction"].status, "FAILED")
        self.assertEqual(failed["invoice"].status, "FAILED")
        self.assertEqual(failed["subscription"].status, "FAILED")
        self.assertEqual(
            get_my_subscription(self.user, self.session)["plan"].name,
            "Free",
        )

        new_checkout = self.start_starter_checkout()
        self.assertNotEqual(new_checkout["invoice"].id, invoice_id)
        self.assertEqual(new_checkout["subscription"].status, "PENDING")

        success = self.make_payment(new_checkout["invoice"].id, "success")

        self.assertEqual(success["transaction"].status, "SUCCESS")
        self.assertEqual(success["invoice"].status, "PAID")
        self.assertEqual(success["subscription"].status, "ACTIVE")
        self.assertEqual(
            get_my_subscription(self.user, self.session)["plan"].name,
            "Starter",
        )
        self.assertEqual(
            self.session.get(Subscription, free["subscription"].id).status,
            "CANCELLED",
        )
        self.assertEqual(
            {invoice.status for invoice in list_my_invoices(self.user, self.session)},
            {"FAILED", "PAID"},
        )
        self.assertEqual(
            {transaction.status for transaction in list_my_transactions(self.user, self.session)},
            {"FAILED", "SUCCESS"},
        )

    def test_cancel_checkout_removes_it_without_a_transaction(self):
        checkout = self.start_starter_checkout()
        invoice_id = checkout["invoice"].id
        subscription_id = checkout["subscription"].id

        result = cancel_checkout(invoice_id, self.user, self.session)

        self.assertEqual(result["message"], "Đã đóng mô phỏng thanh toán")
        self.assertIsNone(self.session.get(Invoice, invoice_id))
        self.assertIsNone(self.session.get(Subscription, subscription_id))
        self.assertEqual(list_my_invoices(self.user, self.session), [])
        self.assertEqual(list_my_transactions(self.user, self.session), [])

        new_checkout = self.start_starter_checkout()
        self.assertEqual(new_checkout["subscription"].status, "PENDING")

    def test_cancel_legacy_pending_checkout_keeps_existing_transactions(self):
        checkout = self.start_starter_checkout()
        invoice = checkout["invoice"]
        transaction = PaymentTransaction(
            invoice_id=invoice.id,
            amount=invoice.amount,
            payment_method="mock",
            status="FAILED",
        )
        self.session.add(transaction)
        self.session.commit()

        cancel_checkout(invoice.id, self.user, self.session)

        self.assertEqual(self.session.get(Invoice, invoice.id).status, "FAILED")
        self.assertEqual(
            self.session.get(Subscription, checkout["subscription"].id).status,
            "CANCELLED",
        )
        self.assertEqual(len(list_my_transactions(self.user, self.session)), 1)
        self.assertEqual(len(list_my_invoices(self.user, self.session)), 1)
        self.assertEqual(self.start_starter_checkout()["subscription"].status, "PENDING")

    def test_pending_invoice_is_private_and_failed_payment_does_not_activate(self):
        checkout = self.start_starter_checkout()
        invoice_id = checkout["invoice"].id

        self.assertIsNone(get_my_subscription(self.user, self.session))

        with self.assertRaises(HTTPException) as error:
            self.make_payment(invoice_id, "success", self.other_user)

        self.assertEqual(error.exception.status_code, 404)
        self.assertEqual(self.session.get(Invoice, invoice_id).status, "UNPAID")
        self.assertEqual(checkout["subscription"].status, "PENDING")
        self.assertEqual(list_my_transactions(self.user, self.session), [])
        self.assertEqual(list_my_invoices(self.other_user, self.session), [])

        failed = self.make_payment(invoice_id, "failed")

        self.assertEqual(failed["invoice"].status, "FAILED")
        self.assertEqual(failed["subscription"].status, "FAILED")
        self.assertIsNone(get_my_subscription(self.user, self.session))
        self.assertEqual(list_my_transactions(self.other_user, self.session), [])

    def test_paid_invoice_cannot_create_a_second_successful_transaction(self):
        checkout = self.start_starter_checkout()
        invoice_id = checkout["invoice"].id
        self.make_payment(invoice_id, "success")

        with self.assertRaises(HTTPException) as error:
            self.make_payment(invoice_id, "success")

        self.assertEqual(error.exception.status_code, 409)
        transactions = list_my_transactions(self.user, self.session)
        self.assertEqual(len(transactions), 1)
        self.assertEqual(transactions[0].status, "SUCCESS")

    def test_active_plan_cannot_be_reselected_or_downgraded(self):
        free = create_subscription(
            CreateSubscriptionRequest(plan_id=self.free_plan.id),
            self.user,
            self.session,
        )
        starter_checkout = self.start_starter_checkout()
        self.make_payment(starter_checkout["invoice"].id, "success")

        for plan in (self.free_plan, self.starter_plan):
            with self.subTest(plan=plan.name):
                with self.assertRaises(HTTPException) as error:
                    create_subscription(
                        CreateSubscriptionRequest(plan_id=plan.id),
                        self.user,
                        self.session,
                    )

                self.assertEqual(error.exception.status_code, 409)

        upgrade = create_subscription(
            CreateSubscriptionRequest(plan_id=self.pro_plan.id),
            self.user,
            self.session,
        )

        self.assertEqual(upgrade["subscription"].status, "PENDING")
        self.assertEqual(upgrade["invoice"].amount, self.pro_plan.price)
        self.assertEqual(
            get_my_subscription(self.user, self.session)["plan"].name,
            "Starter",
        )
        self.assertEqual(
            self.session.get(Subscription, free["subscription"].id).status,
            "CANCELLED",
        )


if __name__ == "__main__":
    unittest.main()
