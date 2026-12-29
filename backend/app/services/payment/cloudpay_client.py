import hashlib
import hmac
import json
import os
import time

import httpx

from app.services.payment.base import PaymentProvider


class CloudPayClient(PaymentProvider):
    def __init__(self) -> None:
        self.base_url = os.getenv("CLOUDPAY_BASE_URL", "").rstrip("/")
        self.api_secret = os.getenv("CLOUDPAY_API_SECRET", "")
        self.webhook_secret = os.getenv("CLOUDPAY_WEBHOOK_SECRET", "")
        self.backend_public_url = os.getenv("BACKEND_PUBLIC_URL", "").rstrip("/")
        self.frontend_public_url = os.getenv("FRONTEND_PUBLIC_URL", "").rstrip("/")
        missing = [
            name
            for name, value in (
                ("CLOUDPAY_BASE_URL", self.base_url),
                ("CLOUDPAY_API_SECRET", self.api_secret),
                ("CLOUDPAY_WEBHOOK_SECRET", self.webhook_secret),
                ("BACKEND_PUBLIC_URL", self.backend_public_url),
                ("FRONTEND_PUBLIC_URL", self.frontend_public_url),
            )
            if not value
        ]
        if missing:
            raise RuntimeError(f"Thiếu cấu hình CloudPay: {', '.join(missing)}")

    @staticmethod
    def _headers(raw_body: bytes, secret: str) -> dict[str, str]:
        timestamp = str(int(time.time()))
        signature = hmac.new(
            secret.encode("utf-8"),
            timestamp.encode("ascii") + b"." + raw_body,
            hashlib.sha256,
        ).hexdigest()
        # Chữ ký luôn tính trên đúng raw body bytes, không serialize lại JSON.
        return {
            "X-CloudPay-Timestamp": timestamp,
            "X-CloudPay-Signature": signature,
        }

    def create_session(self, payload: dict, idempotency_key: str) -> dict:
        body = {
            **payload,
            "return_url": f"{self.frontend_public_url}/billing/return",
            "webhook_url": f"{self.backend_public_url}/api/billing/webhook/cloudpay",
        }
        raw_body = json.dumps(
            body, separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8")
        headers = self._headers(raw_body, self.api_secret)
        headers["Content-Type"] = "application/json"
        headers["X-Idempotency-Key"] = idempotency_key

        try:
            response = httpx.post(
                f"{self.base_url}/v1/sessions",
                content=raw_body,
                headers=headers,
                timeout=10.0,
            )
            response.raise_for_status()
        except httpx.HTTPError as error:
            raise RuntimeError(f"Không thể tạo phiên CloudPay: {error}") from error

        return response.json()

    def get_session(self, session_id: str) -> dict:
        headers = self._headers(b"", self.api_secret)
        try:
            response = httpx.get(
                f"{self.base_url}/v1/sessions/{session_id}",
                headers=headers,
                timeout=10.0,
            )
            response.raise_for_status()
        except httpx.HTTPError as error:
            raise RuntimeError(f"Không thể kiểm tra phiên CloudPay: {error}") from error

        return response.json()

    def verify_webhook(
        self, timestamp: str | None, signature: str | None, raw_body: bytes
    ) -> bool:
        if (
            not timestamp
            or not signature
            or not timestamp.isascii()
            or not signature.isascii()
            or not self.webhook_secret
        ):
            return False
        try:
            issued_at = int(timestamp)
        except ValueError:
            return False
        if abs(int(time.time()) - issued_at) > 300:
            return False

        expected = hmac.new(
            self.webhook_secret.encode("utf-8"),
            timestamp.encode("ascii") + b"." + raw_body,
            hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(expected, signature)
