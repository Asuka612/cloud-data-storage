import os
import unittest


os.environ.setdefault("JWT_SECRET", "test-only-secret-for-unit-tests")

from pydantic import ValidationError  # noqa: E402

from app.schemas.billing import MockPaymentRequest  # noqa: E402


class MockPaymentRequestTests(unittest.TestCase):
    def test_accepts_success_and_failure_results(self):
        for result in ("success", "failed"):
            self.assertEqual(MockPaymentRequest(result=result).result, result)

    def test_rejects_cancel_and_unknown_results(self):
        for result in ("cancelled", "approved"):
            with self.assertRaises(ValidationError):
                MockPaymentRequest(result=result)
