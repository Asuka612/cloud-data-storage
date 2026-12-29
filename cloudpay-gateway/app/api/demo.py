from datetime import timedelta

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import update

from app.config import settings
from app.database import SessionLocal
from app.models import PaymentSession, WebhookDelivery, utc_now


router = APIRouter(prefix="/v1/demo", tags=["demo"])


@router.post("/sessions/{session_id}/replay", status_code=status.HTTP_202_ACCEPTED)
def replay_webhook(session_id: str):
    if not settings.demo_mode_enabled:
        raise HTTPException(status_code=404, detail="Not found")
    with SessionLocal() as db:
        payment = db.get(PaymentSession, session_id)
        if payment is None:
            raise HTTPException(status_code=404, detail="Session not found")
        delivery = payment.delivery
        if delivery is None:
            raise HTTPException(status_code=409, detail="Session has no webhook event")
        result = db.execute(
            update(WebhookDelivery)
            .where(
                WebhookDelivery.delivery_id == delivery.delivery_id,
                WebhookDelivery.status != "SENDING",
            )
            .values(
                status="PENDING",
                attempt_count=0,
                last_http_status=None,
                last_response_body=None,
                dead_letter=False,
                next_retry_at=utc_now() + timedelta(seconds=1),
                delivered_at=None,
            )
        )
        if result.rowcount != 1:
            db.rollback()
            raise HTTPException(status_code=409, detail="Webhook delivery is in progress")
        db.commit()
        return {"event_id": delivery.event_id, "status": "scheduled"}
