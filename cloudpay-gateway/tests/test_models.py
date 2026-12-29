import unittest

from sqlalchemy import BigInteger

from app.models import PaymentSession, WebhookDelivery


class ModelSchemaTests(unittest.TestCase):
    def test_payment_session_amount_and_completion_timestamp(self):
        self.assertIn("session_id", PaymentSession.__table__.c)
        self.assertIsInstance(PaymentSession.__table__.c.amount.type, BigInteger)
        self.assertIn("completed_at", PaymentSession.__table__.c)
        self.assertTrue(PaymentSession.__table__.c.provider_txn_id.unique)

    def test_webhook_delivery_schema_and_uppercase_states(self):
        columns = WebhookDelivery.__table__.c
        self.assertIn("delivery_id", columns)
        for name in (
            "event_type",
            "target_url",
            "next_retry_at",
            "last_http_status",
            "delivered_at",
        ):
            self.assertIn(name, columns)
        self.assertEqual(columns.status.default.arg, "PENDING")
