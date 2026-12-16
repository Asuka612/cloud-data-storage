import base64
import hashlib
import os
import unittest


os.environ.setdefault("JWT_SECRET", "test-only-secret-for-unit-tests")

from app.core.security import (  # noqa: E402
    needs_password_rehash,
    verify_password,
)


class LegacyPasswordVerificationTests(unittest.TestCase):
    def setUp(self):
        self.password = "legacy-password-for-test"
        salt = "test-salt"
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            self.password.encode("utf-8"),
            salt.encode("utf-8"),
            1_000,
            dklen=32,
        )
        encoded_digest = base64.b64encode(digest).decode("ascii").rstrip("=")
        self.legacy_hash = f"pbkdf2_sha256$1000${salt}${encoded_digest}"

    def test_verifies_legacy_pbkdf2_hash(self):
        self.assertTrue(verify_password(self.password, self.legacy_hash))
        self.assertTrue(needs_password_rehash(self.legacy_hash))

    def test_rejects_wrong_password_and_malformed_legacy_hash(self):
        self.assertFalse(verify_password("wrong-password", self.legacy_hash))
        self.assertFalse(verify_password(self.password, "pbkdf2_sha256$invalid"))
