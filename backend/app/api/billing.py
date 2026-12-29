import hashlib
import json
import uuid
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.auth import get_current_user
from app.models.billing import Invoice, PaymentEvent, Plan, Subscription, Transaction
from app.models.user import User
from app.services.billing_service import get_active_quota_bytes
from app.services.payment import get_payment_provider

router = APIRouter(prefix="/api/billing", tags=["Billing"])


class CheckoutRequest(BaseModel):
    plan_code: str = Field(min_length=2, max_length=32)


def _invoice_data(invoice: Invoice, transaction: Transaction | None = None) -> dict:
    return {
        "invoice_id": invoice.invoice_id,
        "subscription_id": invoice.subscription_id,
        "amount": invoice.amount,
        "currency": invoice.currency,
        "status": invoice.status,
        "created_at": invoice.created_at,
        "paid_at": invoice.paid_at,
        "checkout_url": transaction.checkout_url if transaction else None,
    }


def _request_checkout_session(
    db: Session,
    transaction: Transaction,
    invoice: Invoice,
    plan: Plan,
    idempotency_key: str,
) -> dict:
    try:
        session = get_payment_provider().create_session(
            {
                "merchant_id": "cloudvault",
                "order_ref": invoice.invoice_id,
                "amount": invoice.amount,
                "currency": invoice.currency,
                "description": f"Gói {plan.name} - CloudVault",
            },
            idempotency_key=idempotency_key,
        )
        transaction.provider_session_id = session["session_id"]
        transaction.checkout_url = session["checkout_url"]
        transaction.failure_reason = None
        db.commit()
    except (KeyError, RuntimeError, TypeError, ValueError) as error:
        transaction.failure_reason = str(error)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Không thể tạo phiên thanh toán",
        ) from error

    return {
        "invoice_id": invoice.invoice_id,
        "checkout_url": transaction.checkout_url,
        "status": invoice.status,
    }


@router.get("/plans")
def list_plans(db: Session = Depends(get_db)):
    plans = (
        db.query(Plan)
        .filter(Plan.is_active.is_(True))
        .order_by(Plan.price_vnd.asc())
        .all()
    )
    return {
        "items": [
            {
                "plan_code": plan.plan_code,
                "name": plan.name,
                "description": plan.description,
                "storage_limit_bytes": plan.storage_limit_bytes,
                "price_vnd": plan.price_vnd,
                "currency": plan.currency,
                "billing_days": plan.billing_days,
            }
            for plan in plans
        ]
    }


@router.get("/subscription")
def get_my_subscription(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    quota_bytes = get_active_quota_bytes(db, current_user.user_id)
    subscription = (
        db.query(Subscription)
        .filter(
            Subscription.user_id == current_user.user_id,
            Subscription.status == "ACTIVE",
            Subscription.end_date >= datetime.utcnow(),
        )
        .order_by(Subscription.end_date.desc())
        .first()
    )
    plan = db.get(Plan, subscription.plan_id) if subscription else None
    return {
        "plan_code": plan.plan_code if plan else "free",
        "plan_name": plan.name if plan else "Free",
        "quota_bytes": quota_bytes,
        "end_date": subscription.end_date if subscription else None,
    }


@router.post("/checkout")
def create_checkout(
    payload: CheckoutRequest,
    idempotency_header: str | None = Header(
        default=None, alias="Idempotency-Key"
    ),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not idempotency_header or len(idempotency_header) > 64:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Idempotency-Key là bắt buộc và tối đa 64 ký tự",
        )

    # Giới hạn khóa idempotency theo user để tránh xung đột giữa tài khoản.
    scoped_key = f"{current_user.user_id}:{idempotency_header}"
    existing = (
        db.query(Transaction, Invoice)
        .join(Invoice, Invoice.invoice_id == Transaction.invoice_id)
        .filter(Transaction.idempotency_key == scoped_key)
        .first()
    )
    if existing:
        transaction, invoice = existing
        if invoice.user_id != current_user.user_id:
            raise HTTPException(status_code=409, detail="Idempotency-Key đã được sử dụng")
        if (
            invoice.status == "UNPAID"
            and transaction.status == "PENDING"
            and not transaction.checkout_url
        ):
            subscription = db.get(Subscription, invoice.subscription_id)
            plan = db.get(Plan, subscription.plan_id) if subscription else None
            if plan is not None:
                return _request_checkout_session(
                    db, transaction, invoice, plan, scoped_key
                )
        return {
            "invoice_id": invoice.invoice_id,
            "checkout_url": transaction.checkout_url,
            "status": invoice.status,
        }

    plan = (
        db.query(Plan)
        .filter(Plan.plan_code == payload.plan_code, Plan.is_active.is_(True))
        .first()
    )
    if plan is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy gói dịch vụ")

    now = datetime.utcnow()
    subscription = Subscription(
        user_id=current_user.user_id,
        plan_id=plan.plan_id,
        storage_limit_bytes=plan.storage_limit_bytes,
        billing_days=plan.billing_days,
        status="PENDING",
    )
    db.add(subscription)
    db.flush()

    invoice = Invoice(
        user_id=current_user.user_id,
        subscription_id=subscription.subscription_id,
        amount=plan.price_vnd,
        currency=plan.currency,
        status="UNPAID",
        due_at=now + timedelta(days=1),
    )
    db.add(invoice)
    db.flush()

    transaction = Transaction(
        invoice_id=invoice.invoice_id,
        provider="cloudpay",
        idempotency_key=scoped_key,
        amount=plan.price_vnd,
        currency=plan.currency,
        status="PENDING",
    )
    db.add(transaction)

    if plan.price_vnd == 0:
        # Khóa các gói đang hoạt động để chỉ một gói được thay thế trong transaction.
        old_subscriptions = (
            db.query(Subscription)
            .filter(
                Subscription.user_id == current_user.user_id,
                Subscription.status == "ACTIVE",
            )
            .with_for_update()
            .all()
        )
        for old in old_subscriptions:
            old.status = "CANCELED"
            old.end_date = now
        subscription.status = "ACTIVE"
        subscription.start_date = now
        subscription.end_date = now + timedelta(days=plan.billing_days)
        invoice.status = "PAID"
        invoice.paid_at = now
        transaction.status = "SUCCESS"
        transaction.paid_at = now
        db.commit()
        return {
            "invoice_id": invoice.invoice_id,
            "checkout_url": None,
            "status": invoice.status,
        }

    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(status_code=409, detail="Idempotency-Key đã được sử dụng") from error

    return _request_checkout_session(db, transaction, invoice, plan, scoped_key)


@router.get("/invoices")
def list_my_invoices(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Invoice, Transaction)
        .outerjoin(Transaction, Transaction.invoice_id == Invoice.invoice_id)
        .filter(Invoice.user_id == current_user.user_id)
        .order_by(Invoice.created_at.desc(), Transaction.created_at.desc())
        .all()
    )
    latest_by_invoice = {}
    for invoice, transaction in rows:
        if invoice.invoice_id not in latest_by_invoice:
            latest_by_invoice[invoice.invoice_id] = (invoice, transaction)
    return {
        "items": [
            _invoice_data(invoice, transaction)
            for invoice, transaction in latest_by_invoice.values()
        ]
    }


@router.get("/invoices/{invoice_id}")
def get_my_invoice(
    invoice_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = (
        db.query(Invoice, Transaction)
        .outerjoin(Transaction, Transaction.invoice_id == Invoice.invoice_id)
        .filter(
            Invoice.invoice_id == invoice_id,
            Invoice.user_id == current_user.user_id,
        )
        .order_by(Transaction.created_at.desc())
        .first()
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy hóa đơn")

    invoice, transaction = row
    subscription = db.get(Subscription, invoice.subscription_id)
    return {
        **_invoice_data(invoice, transaction),
        "failure_reason": transaction.failure_reason if transaction else None,
        "quota_bytes": (
            subscription.storage_limit_bytes if invoice.status == "PAID" else None
        ),
    }


@router.post("/invoices/{invoice_id}/checkout")
def retry_invoice_checkout(
    invoice_id: str,
    idempotency_header: str | None = Header(
        default=None, alias="Idempotency-Key"
    ),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    invoice = (
        db.query(Invoice)
        .filter(
            Invoice.invoice_id == invoice_id,
            Invoice.user_id == current_user.user_id,
        )
        # Khóa hóa đơn để hai lần yêu cầu thanh toán lại không cùng tạo phiên.
        .with_for_update()
        .first()
    )
    if invoice is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy hóa đơn")
    if invoice.status != "UNPAID":
        raise HTTPException(status_code=409, detail="Hóa đơn không còn chờ thanh toán")

    subscription = db.get(Subscription, invoice.subscription_id)
    plan = db.get(Plan, subscription.plan_id) if subscription else None
    if subscription is None or plan is None:
        raise HTTPException(status_code=409, detail="Không tìm thấy gói của hóa đơn")

    if not idempotency_header or len(idempotency_header) > 64:
        raise HTTPException(
            status_code=400,
            detail="Idempotency-Key là bắt buộc và tối đa 64 ký tự",
        )

    scoped_key = f"{current_user.user_id}:{idempotency_header}"
    existing = (
        db.query(Transaction)
        .filter(
            Transaction.invoice_id == invoice.invoice_id,
            Transaction.idempotency_key == scoped_key,
        )
        .first()
    )
    if existing:
        if existing.checkout_url:
            return {
                "invoice_id": invoice.invoice_id,
                "checkout_url": existing.checkout_url,
                "status": invoice.status,
            }
        return _request_checkout_session(db, existing, invoice, plan, scoped_key)

    transaction = Transaction(
        invoice_id=invoice.invoice_id,
        provider="cloudpay",
        idempotency_key=scoped_key,
        amount=invoice.amount,
        currency=invoice.currency,
        status="PENDING",
    )
    db.add(transaction)
    db.commit()

    return _request_checkout_session(db, transaction, invoice, plan, scoped_key)


@router.post("/webhook/cloudpay")
async def cloudpay_webhook(request: Request, db: Session = Depends(get_db)):
    raw_body = await request.body()
    timestamp = request.headers.get("X-CloudPay-Timestamp")
    signature = request.headers.get("X-CloudPay-Signature")
    provider = get_payment_provider()
    signature_valid = provider.verify_webhook(timestamp, signature, raw_body)

    payload = None
    if signature_valid:
        try:
            payload = json.loads(raw_body)
            if not isinstance(payload, dict):
                raise ValueError("Webhook JSON phải là object")
        except (json.JSONDecodeError, ValueError):
            payload = None

    if payload is not None and isinstance(payload.get("event_id"), str):
        event_id = payload["event_id"][:100]
    else:
        event_id = f"rejected-{hashlib.sha256(raw_body).hexdigest()[:64]}"

    existing_event = (
        db.query(PaymentEvent)
        .filter(
            PaymentEvent.provider == "cloudpay",
            PaymentEvent.event_id == event_id,
        )
        .first()
    )
    if existing_event:
        if not signature_valid:
            existing_event.process_status = "REJECTED_SIGNATURE"
            existing_event.error_detail = "Chữ ký webhook không hợp lệ"
            db.commit()
            raise HTTPException(status_code=401, detail="Chữ ký webhook không hợp lệ")
        existing_event.process_status = "IGNORED_DUPLICATE"
        existing_event.error_detail = "event_id đã được xử lý trước đó"
        db.commit()
        return {"status": "duplicate"}

    event = PaymentEvent(
        provider="cloudpay",
        event_id=event_id,
        event_type=str(payload.get("event_type", "unverified"))[:100]
        if payload
        else "unverified",
        order_ref=str(payload.get("order_ref", ""))[:100] or None
        if payload
        else None,
        signature_received=signature[:128] if signature else None,
        signature_valid=signature_valid,
        raw_payload=raw_body.decode("utf-8", errors="replace"),
        process_status="REJECTED_SIGNATURE",
        error_detail=None,
    )
    db.add(event)

    if not signature_valid:
        db.commit()
        raise HTTPException(status_code=401, detail="Chữ ký webhook không hợp lệ")

    if payload is None:
        event.process_status = "REJECTED_MISMATCH"
        event.error_detail = "Webhook JSON không hợp lệ"
        db.commit()
        raise HTTPException(status_code=400, detail="Webhook JSON không hợp lệ")

    event_type = payload.get("event_type")
    order_ref = payload.get("order_ref")
    amount = payload.get("amount")
    currency = payload.get("currency")
    provider_session_id = payload.get("session_id")
    if (
        not isinstance(payload.get("event_id"), str)
        or not payload.get("event_id")
        or not isinstance(order_ref, str)
        or not isinstance(amount, int)
        or isinstance(amount, bool)
        or not isinstance(currency, str)
        or not isinstance(provider_session_id, str)
    ):
        event.process_status = "REJECTED_MISMATCH"
        event.error_detail = "Thiếu trường giao dịch bắt buộc"
        db.commit()
        raise HTTPException(status_code=400, detail="Dữ liệu giao dịch không hợp lệ")

    # Khóa giao dịch và hóa đơn trong cùng transaction để webhook không cộng quota đúp.
    transaction = (
        db.query(Transaction)
        .filter(Transaction.provider_session_id == provider_session_id)
        .with_for_update()
        .first()
    )
    if transaction is None:
        event.process_status = "REJECTED_MISMATCH"
        event.error_detail = "Không tìm thấy phiên thanh toán"
        db.commit()
        raise HTTPException(status_code=400, detail="Không tìm thấy giao dịch")

    invoice = (
        db.query(Invoice)
        .filter(Invoice.invoice_id == order_ref)
        .with_for_update()
        .first()
    )
    subscription = db.get(Subscription, invoice.subscription_id) if invoice else None
    if (
        invoice is None
        or invoice.invoice_id != transaction.invoice_id
        or amount != invoice.amount
        or currency != invoice.currency
    ):
        event.process_status = "REJECTED_MISMATCH"
        event.error_detail = "Invoice, số tiền hoặc currency không khớp"
        db.commit()
        raise HTTPException(status_code=400, detail="Thông tin hóa đơn không khớp")

    if subscription is None:
        event.process_status = "REJECTED_MISMATCH"
        event.error_detail = "Không tìm thấy subscription"
        db.commit()
        raise HTTPException(status_code=400, detail="Không tìm thấy subscription")

    if invoice.status == "PAID":
        event.process_status = "IGNORED_DUPLICATE"
        event.error_detail = "Hóa đơn đã được thanh toán"
        db.commit()
        return {"status": "duplicate"}

    now = datetime.utcnow()
    payment_status = payload.get("status")
    if event_type == "payment.succeeded" and payment_status == "succeeded":
        provider_txn_id = payload.get("provider_txn_id")
        if provider_txn_id is not None:
            other_transaction = (
                db.query(Transaction)
                .filter(
                    Transaction.provider_txn_id == str(provider_txn_id),
                    Transaction.transaction_id != transaction.transaction_id,
                )
                .first()
            )
            if other_transaction:
                event.process_status = "REJECTED_MISMATCH"
                event.error_detail = "provider_txn_id đã được sử dụng"
                db.commit()
                raise HTTPException(status_code=400, detail="Giao dịch đã tồn tại")
        old_subscriptions = (
            db.query(Subscription)
            .filter(
                Subscription.user_id == invoice.user_id,
                Subscription.status == "ACTIVE",
                Subscription.subscription_id != subscription.subscription_id,
            )
            .with_for_update()
            .all()
        )
        for old in old_subscriptions:
            old.status = "CANCELED"
            old.end_date = now

        invoice.status = "PAID"
        invoice.paid_at = now
        transaction.status = "SUCCESS"
        transaction.provider_txn_id = str(provider_txn_id)[:100] if provider_txn_id else None
        transaction.paid_at = now
        subscription.status = "ACTIVE"
        subscription.start_date = now
        subscription.end_date = now + timedelta(days=subscription.billing_days)
        event.process_status = "PROCESSED"
    elif event_type in ("payment.failed", "payment.canceled") and payment_status in (
        "failed",
        "canceled",
    ):
        subscription.status = "FAILED" if payment_status == "failed" else "CANCELED"
        invoice.status = "FAILED" if payment_status == "failed" else "CANCELED"
        transaction.status = "FAILED" if payment_status == "failed" else "CANCELED"
        transaction.failure_reason = str(payload.get("failure_reason", payment_status))
        event.process_status = "PROCESSED"
    else:
        event.process_status = "REJECTED_MISMATCH"
        event.error_detail = "Loại sự kiện và trạng thái thanh toán không khớp"
        db.commit()
        raise HTTPException(status_code=400, detail="Trạng thái thanh toán không hợp lệ")

    provider_txn_id = payload.get("provider_txn_id")
    if provider_txn_id is not None:
        transaction.provider_txn_id = str(provider_txn_id)[:100]
    db.commit()
    return {"status": "processed"}
