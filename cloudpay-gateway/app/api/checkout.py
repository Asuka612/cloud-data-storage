import asyncio
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import urlencode

import segno
from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import update

from app.config import settings
from app.database import SessionLocal
from app.models import PaymentSession, WebhookDelivery, utc_now
from app.security import make_return_url, sign_mobile_token, url_host, verify_mobile_token


router = APIRouter(tags=["checkout"])
templates = Jinja2Templates(directory=str(Path(__file__).resolve().parent.parent / "templates"))

_FINAL_STATUSES = frozenset({"succeeded", "failed", "canceled"})
_LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1", "0.0.0.0", "::1"})


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _expires_ts(value: datetime) -> int:
    return int(_as_utc(value).timestamp())


def _format_amount(amount: int) -> str:
    return f"{amount:,}".replace(",", ".")


def _is_local_public_url() -> bool:
    host = url_host(settings.public_base_url)
    return host in _LOCAL_HOSTS if host is not None else False


def _build_qr_svg(payment: PaymentSession) -> tuple[str, str]:
    token = sign_mobile_token(
        settings.api_secret,
        payment.session_id,
        _expires_ts(payment.expires_at),
    )
    mobile_url = f"{settings.public_base_url}/mobile/{payment.session_id}?{urlencode({'t': token})}"
    qr_svg = segno.make(mobile_url, error="m").png_data_uri(
        scale=8,
        border=4,
        dark="#000000",
        light="#ffffff",
    )
    return mobile_url, qr_svg


async def _finalize_payment_session(
    session_id: str,
    action: Literal["succeeded", "failed", "canceled"],
    demo_delay: bool = False,
) -> str:
    if demo_delay:
        if not settings.demo_mode_enabled:
            raise HTTPException(status_code=403, detail="Demo controls are disabled")
        await asyncio.sleep(5)

    with SessionLocal() as db:
        payment = db.get(PaymentSession, session_id)
        if payment is None:
            raise HTTPException(status_code=404, detail="Session not found")
        now = utc_now()
        if payment.status == "expired":
            raise HTTPException(status_code=410, detail="Session has expired")
        if payment.status != "pending":
            raise HTTPException(status_code=409, detail="Session has already been finalized")
        if _as_utc(payment.expires_at) <= now:
            payment.status = "expired"
            db.commit()
            raise HTTPException(status_code=410, detail="Session has expired")

        provider_txn_id = f"cpg_{uuid.uuid4().hex}"
        # Cập nhật có điều kiện để chỉ một thiết bị (laptop hoặc điện thoại) chốt được phiên.
        result = db.execute(
            update(PaymentSession)
            .where(
                PaymentSession.session_id == session_id,
                PaymentSession.status == "pending",
                PaymentSession.expires_at > now,
            )
            .values(status=action, provider_txn_id=provider_txn_id, completed_at=now)
            .execution_options(synchronize_session=False)
        )
        if result.rowcount != 1:
            db.rollback()
            current = db.get(PaymentSession, session_id)
            if (
                current is not None
                and current.status == "pending"
                and _as_utc(current.expires_at) <= utc_now()
            ):
                current.status = "expired"
                db.commit()
                raise HTTPException(status_code=410, detail="Session has expired")
            raise HTTPException(status_code=409, detail="Session has already been finalized")

        event_id = str(uuid.uuid4())
        event_type = f"payment.{action}"
        payload_json = json.dumps(
            {
                "event_id": event_id,
                "event_type": event_type,
                "session_id": payment.session_id,
                "order_ref": payment.order_ref,
                "amount": payment.amount,
                "currency": payment.currency,
                "provider_txn_id": provider_txn_id,
                "status": action,
            },
            ensure_ascii=False,
            separators=(",", ":"),
        )
        db.add(
            WebhookDelivery(
                event_id=event_id,
                session_id=payment.session_id,
                event_type=event_type,
                target_url=payment.webhook_url,
                payload_json=payload_json,
                status="PENDING",
                attempt_count=0,
                dead_letter=False,
                next_retry_at=now,
            )
        )
        return_url = make_return_url(payment.return_url, payment.order_ref)
        db.commit()
        return return_url


@router.get("/checkout/{session_id}", response_class=HTMLResponse)
def checkout(request: Request, session_id: str):
    with SessionLocal() as db:
        payment = db.get(PaymentSession, session_id)
        if payment is None:
            raise HTTPException(status_code=404, detail="Session not found")
        if payment.status == "pending" and _as_utc(payment.expires_at) <= datetime.now(timezone.utc):
            payment.status = "expired"
            db.commit()

        qr_svg = None
        mobile_url = None
        if payment.status == "pending":
            mobile_url, qr_svg = _build_qr_svg(payment)

        return templates.TemplateResponse(
            request=request,
            name="checkout.html",
            context={
                "session": payment,
                "amount_display": _format_amount(payment.amount),
                "expires_at_iso": _as_utc(payment.expires_at).isoformat(),
                "demo_mode": settings.demo_mode_enabled,
                "qr_svg": qr_svg,
                "mobile_url": mobile_url,
                "is_local_qr": _is_local_public_url(),
            },
        )


@router.get("/checkout/{session_id}/status")
def checkout_status(session_id: str):
    # Endpoint nhẹ để trình duyệt máy tính polling trạng thái sau khi hiện mã QR.
    with SessionLocal() as db:
        payment = db.get(PaymentSession, session_id)
        if payment is None:
            raise HTTPException(status_code=404, detail="Session not found")
        if payment.status == "pending" and _as_utc(payment.expires_at) <= datetime.now(timezone.utc):
            payment.status = "expired"
            db.commit()

        return JSONResponse(
            {
                "status": payment.status,
                "return_url": (
                    make_return_url(payment.return_url, payment.order_ref)
                    if payment.status in _FINAL_STATUSES
                    else None
                ),
            }
        )


@router.post("/checkout/{session_id}/action")
async def checkout_action(
    session_id: str,
    action: Annotated[Literal["succeeded", "failed", "canceled"], Form()],
    demo_delay: Annotated[bool, Form()] = False,
):
    return_url = await _finalize_payment_session(
        session_id=session_id,
        action=action,
        demo_delay=demo_delay,
    )
    return RedirectResponse(return_url, status_code=303)


@router.get("/mobile/{session_id}", response_class=HTMLResponse)
def mobile_checkout(request: Request, session_id: str, t: str | None = None):
    with SessionLocal() as db:
        payment = db.get(PaymentSession, session_id)
        if payment is None:
            raise HTTPException(status_code=404, detail="Session not found")
        if payment.status == "pending" and _as_utc(payment.expires_at) <= datetime.now(timezone.utc):
            payment.status = "expired"
            db.commit()

        if not verify_mobile_token(
            settings.api_secret,
            payment.session_id,
            _expires_ts(payment.expires_at),
            t,
        ):
            return templates.TemplateResponse(
                request=request,
                name="mobile_checkout.html",
                context={"token_valid": False, "session": None},
                status_code=403,
            )

        return templates.TemplateResponse(
            request=request,
            name="mobile_checkout.html",
            context={
                "token_valid": True,
                "session": payment,
                "token": (t or "").strip().lower(),
                "amount_display": _format_amount(payment.amount),
                "expires_at_iso": _as_utc(payment.expires_at).isoformat(),
            },
        )


@router.post("/mobile/{session_id}/action")
async def mobile_checkout_action(
    request: Request,
    session_id: str,
    action: Annotated[Literal["succeeded", "failed", "canceled"], Form()],
    t: Annotated[str, Form()] = "",
):
    with SessionLocal() as db:
        payment = db.get(PaymentSession, session_id)
        if payment is None:
            raise HTTPException(status_code=404, detail="Session not found")
        if not verify_mobile_token(
            settings.api_secret,
            payment.session_id,
            _expires_ts(payment.expires_at),
            t,
        ):
            return templates.TemplateResponse(
                request=request,
                name="mobile_checkout.html",
                context={"token_valid": False, "session": None},
                status_code=403,
            )

    try:
        await _finalize_payment_session(
            session_id=session_id,
            action=action,
            demo_delay=False,
        )
    except HTTPException as exc:
        # Nếu phiên vừa được chốt ở máy tính hoặc vừa hết hạn, chuyển về GET để hiện trạng thái thật.
        if exc.status_code not in {409, 410}:
            raise

    clean_token = t.strip().lower()
    return RedirectResponse(
        f"/mobile/{session_id}?{urlencode({'t': clean_token})}",
        status_code=303,
    )