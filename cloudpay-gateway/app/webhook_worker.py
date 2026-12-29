import asyncio
from datetime import timedelta

import httpx
from sqlalchemy import select, update

from app.config import settings
from app.database import SessionLocal
from app.models import WebhookDelivery, utc_now
from app.security import sign_payload


POLL_INTERVAL_SECONDS = 1
MAX_ATTEMPTS = 5


async def _deliver_due(client: httpx.AsyncClient) -> bool:
    with SessionLocal() as db:
        delivery = db.scalar(
            select(WebhookDelivery)
            .where(
                WebhookDelivery.status == "PENDING",
                WebhookDelivery.next_retry_at <= utc_now(),
                WebhookDelivery.attempt_count < MAX_ATTEMPTS,
            )
            .order_by(WebhookDelivery.next_retry_at, WebhookDelivery.delivery_id)
            .limit(1)
        )
        if delivery is None:
            return False
        attempt = delivery.attempt_count + 1
        claimed = db.execute(
            update(WebhookDelivery)
            .where(
                WebhookDelivery.delivery_id == delivery.delivery_id,
                WebhookDelivery.status == "PENDING",
                WebhookDelivery.attempt_count == delivery.attempt_count,
            )
            .values(status="SENDING", attempt_count=attempt)
            .execution_options(synchronize_session=False)
        )
        if claimed.rowcount != 1:
            db.rollback()
            return True
        db.commit()
        delivery_id = delivery.delivery_id
        payload = delivery.payload_json.encode("utf-8")
        webhook_url = delivery.target_url

    timestamp = str(int(utc_now().timestamp()))
    headers = {
        "Content-Type": "application/json",
        "X-CloudPay-Timestamp": timestamp,
        "X-CloudPay-Signature": sign_payload(settings.webhook_secret, timestamp, payload),
    }
    try:
        response = await client.post(webhook_url, content=payload, headers=headers)
        status_code = response.status_code
        response_body = response.text[:4000]
        succeeded = 200 <= status_code < 300
    except httpx.HTTPError as error:
        status_code = None
        response_body = str(error)[:4000]
        succeeded = False

    with SessionLocal() as db:
        delivery = db.get(WebhookDelivery, delivery_id)
        if delivery is None:
            return True
        delivery.last_http_status = status_code
        delivery.last_response_body = response_body
        if succeeded:
            delivery.status = "DELIVERED"
            delivery.delivered_at = utc_now()
        elif attempt >= MAX_ATTEMPTS:
            delivery.status = "DEAD_LETTER"
            delivery.dead_letter = True
        else:
            # Thời gian chờ tăng theo cấp số nhân và giới hạn tối đa 30 giây.
            delivery.status = "PENDING"
            delivery.next_retry_at = utc_now() + timedelta(seconds=min(2**attempt, 30))
        db.commit()
    return True


async def run_webhook_worker() -> None:
    with SessionLocal() as db:
        db.execute(
            update(WebhookDelivery)
            .where(
                WebhookDelivery.status == "SENDING",
                WebhookDelivery.attempt_count < MAX_ATTEMPTS,
            )
            .values(status="PENDING", next_retry_at=utc_now())
        )
        db.execute(
            update(WebhookDelivery)
            .where(
                WebhookDelivery.status == "SENDING",
                WebhookDelivery.attempt_count >= MAX_ATTEMPTS,
            )
            .values(status="DEAD_LETTER", dead_letter=True)
        )
        db.commit()

    async with httpx.AsyncClient(timeout=10.0, follow_redirects=False) as client:
        while True:
            did_work = await _deliver_due(client)
            if not did_work:
                await asyncio.sleep(POLL_INTERVAL_SECONDS)
