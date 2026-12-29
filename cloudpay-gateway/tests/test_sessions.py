import asyncio
import json
import time
import unittest
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import patch

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from starlette.requests import Request

from app.database import Base
from app.models import PaymentSession
from app.security import sign_payload
from app.api.sessions import create_session


class SessionCreationTests(unittest.TestCase):
    def test_signed_request_creates_session_with_declared_primary_key(self):
        engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(engine)

        @contextmanager
        def test_session_local():
            with Session(engine, expire_on_commit=False) as db:
                yield db

        settings = SimpleNamespace(
            api_secret="test-api-secret",
            public_base_url="http://localhost:8080",
            frontend_public_url="http://localhost:5173",
            backend_public_url="http://host.docker.internal:8000",
            allowed_return_hosts=frozenset(
                {"localhost", "host.docker.internal"}
            ),
        )
        payload = {
            "merchant_id": "cloudvault",
            "order_ref": "invoice-test",
            "amount": 100,
            "currency": "VND",
            "description": "Test payment",
            "return_url": "http://localhost:5173/billing/return",
            "webhook_url": (
                "http://host.docker.internal:8000/api/billing/webhook/cloudpay"
            ),
        }
        raw_body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        timestamp = str(int(time.time()))
        signature = sign_payload(settings.api_secret, timestamp, raw_body)

        async def receive():
            return {
                "type": "http.request",
                "body": raw_body,
                "more_body": False,
            }

        request = Request(
            {
                "type": "http",
                "method": "POST",
                "path": "/v1/sessions",
                "headers": [],
            },
            receive,
        )

        try:
            with (
                patch("app.api.sessions.SessionLocal", test_session_local),
                patch("app.api.sessions.settings", settings),
            ):
                result = asyncio.run(
                    create_session(
                        request,
                        idempotency_key="session-test-key",
                        timestamp=timestamp,
                        signature=signature,
                    )
                )

            self.assertEqual(result["status"], "pending")
            self.assertTrue(result["session_id"])
            self.assertEqual(
                result["checkout_url"],
                f"http://localhost:8080/checkout/{result['session_id']}",
            )
            with Session(engine) as db:
                saved = db.scalar(select(PaymentSession))
                self.assertEqual(saved.session_id, result["session_id"])
        finally:
            engine.dispose()


if __name__ == "__main__":
    unittest.main()
