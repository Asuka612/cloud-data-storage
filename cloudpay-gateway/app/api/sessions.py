import uuid
from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from app.config import settings
from app.database import SessionLocal
from app.models import PaymentSession
from app.security import url_host, validate_allowed_url, verify_request_signature


router = APIRouter(prefix="/v1/sessions", tags=["sessions"])


class CreateSessionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    merchant_id: str = Field(min_length=1, max_length=200)
    order_ref: str = Field(min_length=1, max_length=255)
    amount: int = Field(strict=True, gt=0, le=9_223_372_036_854_775_807)
    currency: str = Field(min_length=3, max_length=3)
    description: str = Field(max_length=1000)
    return_url: str = Field(min_length=1, max_length=2048)
    webhook_url: str = Field(min_length=1, max_length=2048)
    expires_in_seconds: int = Field(default=900, strict=True, ge=1, le=86400)

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, value: str) -> str:
        normalized = value.upper()
        if normalized != "VND":
            raise ValueError("currency must be VND")
        return normalized


def _aware_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _session_response(session: PaymentSession) -> dict:
    return {
        "session_id": session.session_id,
        "status": session.status,
        "checkout_url": f"{settings.public_base_url}/checkout/{session.session_id}",
        "provider_txn_id": session.provider_txn_id,
        "expires_at": _aware_utc(session.expires_at).isoformat(),
        "merchant_id": session.merchant_id,
        "order_ref": session.order_ref,
        "amount": session.amount,
        "currency": session.currency,
        "description": session.description,
    }


def _verify_or_raise(timestamp: str | None, signature: str | None, raw_body: bytes) -> None:
    if not settings.api_secret:
        raise HTTPException(status_code=503, detail="CloudPay API secret is not configured")
    if not verify_request_signature(settings.api_secret, timestamp, signature, raw_body):
        raise HTTPException(status_code=401, detail="Invalid request signature")


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_session(
    request: Request,
    idempotency_key: Annotated[str | None, Header(alias="X-Idempotency-Key")] = None,
    timestamp: Annotated[str | None, Header(alias="X-CloudPay-Timestamp")] = None,
    signature: Annotated[str | None, Header(alias="X-CloudPay-Signature")] = None,
):
    raw_body = await request.body()
    _verify_or_raise(timestamp, signature, raw_body)
    if not idempotency_key or not idempotency_key.strip():
        raise HTTPException(status_code=400, detail="X-Idempotency-Key is required")
    if len(idempotency_key) > 255:
        raise HTTPException(status_code=400, detail="X-Idempotency-Key is too long")
    try:
        data = CreateSessionRequest.model_validate_json(raw_body)
    except ValidationError as error:
        raise HTTPException(
            status_code=422,
            detail=[
                {"loc": item["loc"], "msg": item["msg"], "type": item["type"]}
                for item in error.errors(include_url=False, include_context=False)
            ],
        ) from error

    with SessionLocal() as db:
        existing = db.scalar(
            select(PaymentSession).where(
                PaymentSession.merchant_id == data.merchant_id,
                PaymentSession.idempotency_key == idempotency_key,
            )
        )
        if existing is not None:
            if existing.status == "pending" and _aware_utc(existing.expires_at) <= datetime.now(timezone.utc):
                existing.status = "expired"
                db.commit()
            return _session_response(existing)

        frontend_host = url_host(settings.frontend_public_url)
        backend_host = url_host(settings.backend_public_url)
        if frontend_host is None or not validate_allowed_url(
            data.return_url, settings.allowed_return_hosts, frontend_host
        ):
            raise HTTPException(status_code=422, detail="return_url host is not allowed")
        if backend_host is None or not validate_allowed_url(
            data.webhook_url, settings.allowed_return_hosts, backend_host
        ):
            raise HTTPException(status_code=422, detail="webhook_url host is not allowed")

        session = PaymentSession(
            session_id=str(uuid.uuid4()),
            merchant_id=data.merchant_id,
            idempotency_key=idempotency_key,
            order_ref=data.order_ref,
            amount=data.amount,
            currency=data.currency,
            description=data.description,
            return_url=data.return_url,
            webhook_url=data.webhook_url,
            expires_at=datetime.now(timezone.utc) + timedelta(seconds=data.expires_in_seconds),
        )
        db.add(session)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            existing = db.scalar(
                select(PaymentSession).where(
                    PaymentSession.merchant_id == data.merchant_id,
                    PaymentSession.idempotency_key == idempotency_key,
                )
            )
            if existing is None:
                raise
            return _session_response(existing)
        db.refresh(session)
        return _session_response(session)


@router.get("/{session_id}")
def get_session(
    session_id: str,
    timestamp: Annotated[str | None, Header(alias="X-CloudPay-Timestamp")] = None,
    signature: Annotated[str | None, Header(alias="X-CloudPay-Signature")] = None,
):
    _verify_or_raise(timestamp, signature, b"")
    with SessionLocal() as db:
        session = db.get(PaymentSession, session_id)
        if session is None:
            raise HTTPException(status_code=404, detail="Session not found")
        if session.status == "pending" and _aware_utc(session.expires_at) <= datetime.now(timezone.utc):
            db.execute(
                update(PaymentSession)
                .where(
                    PaymentSession.session_id == session.session_id,
                    PaymentSession.status == "pending",
                )
                .values(status="expired")
            )
            db.commit()
            db.refresh(session)
        return _session_response(session)
