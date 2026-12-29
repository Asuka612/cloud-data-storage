import time
import unittest

from app.security import (
    make_return_url,
    sign_payload,
    validate_allowed_url,
    verify_request_signature,
)


class SecurityTests(unittest.TestCase):
    def test_request_signature_covers_raw_body_and_timestamp(self):
        timestamp = str(int(time.time()))
        raw_body = b'{"amount":100}'
        signature = sign_payload("shared-secret", timestamp, raw_body)

        self.assertTrue(verify_request_signature("shared-secret", timestamp, signature, raw_body))
        self.assertFalse(verify_request_signature("shared-secret", timestamp, signature, b'{"amount":101}'))
        self.assertFalse(
            verify_request_signature("shared-secret", str(int(timestamp) - 301), signature, raw_body)
        )
        self.assertFalse(verify_request_signature("shared-secret", "１２３", signature, raw_body))
        self.assertFalse(verify_request_signature("shared-secret", timestamp, "☃", raw_body))

    def test_allowed_url_requires_valid_scheme_and_exact_allowlisted_host(self):
        allowed = frozenset({"cloudvault.example.edu"})

        self.assertTrue(validate_allowed_url("https://cloudvault.example.edu/pay", allowed))
        self.assertTrue(
            validate_allowed_url(
                "https://cloudvault.example.edu/pay",
                allowed,
                expected_host="cloudvault.example.edu",
            )
        )
        self.assertFalse(
            validate_allowed_url(
                "https://cloudvault.example.edu/pay",
                allowed,
                expected_host="api.example.edu",
            )
        )
        self.assertFalse(validate_allowed_url("https://evil.example.edu/cloudvault.example.edu", allowed))
        self.assertFalse(validate_allowed_url("javascript:alert(1)", allowed))
        self.assertFalse(validate_allowed_url("https://user@cloudvault.example.edu/", allowed))
        self.assertFalse(validate_allowed_url(" https://cloudvault.example.edu/", allowed))

    def test_return_url_contains_only_encoded_invoice_id(self):
        result = make_return_url(
            "https://cloudvault.example.edu/result?status=paid&keep=yes", "order&1"
        )

        self.assertEqual(result, "https://cloudvault.example.edu/result?invoice_id=order%261")


if __name__ == "__main__":
    unittest.main()
