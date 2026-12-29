from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.auth import require_admin
from app.models.billing import Invoice, PaymentEvent, Subscription, Transaction

router = APIRouter(
    prefix="/api/admin/billing",
    tags=["Admin Billing"],
    dependencies=[Depends(require_admin)],
)


@router.get("/summary")
def get_summary(db: Session = Depends(get_db)):
    total_revenue = (
        db.query(func.coalesce(func.sum(Invoice.amount), 0))
        .filter(Invoice.status == "PAID")
        .scalar()
    )
    counts = {
        state.lower(): db.query(Invoice).filter(Invoice.status == state).count()
        for state in ("PAID", "UNPAID", "FAILED")
    }
    return {
        "total_revenue_vnd": int(total_revenue or 0),
        "counts": {
            "paid": counts["paid"],
            "pending": counts["unpaid"],
            "failed": counts["failed"],
        },
        "rejected_events": db.query(PaymentEvent)
        .filter(
            PaymentEvent.process_status.in_(
                ("REJECTED_SIGNATURE", "REJECTED_MISMATCH")
            )
        )
        .count(),
    }


@router.get("/invoices")
def list_invoices(db: Session = Depends(get_db)):
    invoices = db.query(Invoice).order_by(Invoice.created_at.desc()).limit(200).all()
    items = []
    for invoice in invoices:
        subscription = db.get(Subscription, invoice.subscription_id)
        items.append(
            {
                "invoice_id": invoice.invoice_id,
                "user_id": invoice.user_id,
                "subscription_id": invoice.subscription_id,
                "quota_bytes": (
                    subscription.storage_limit_bytes if subscription else None
                ),
                "amount": invoice.amount,
                "currency": invoice.currency,
                "status": invoice.status,
                "created_at": invoice.created_at,
                "paid_at": invoice.paid_at,
            }
        )
    return {"items": items}


@router.get("/transactions")
def list_transactions(db: Session = Depends(get_db)):
    transactions = (
        db.query(Transaction).order_by(Transaction.created_at.desc()).limit(200).all()
    )
    return {
        "items": [
            {
                "transaction_id": transaction.transaction_id,
                "invoice_id": transaction.invoice_id,
                "provider": transaction.provider,
                "provider_session_id": transaction.provider_session_id,
                "provider_txn_id": transaction.provider_txn_id,
                "amount": transaction.amount,
                "currency": transaction.currency,
                "status": transaction.status,
                "paid_at": transaction.paid_at,
                "failure_reason": transaction.failure_reason,
            }
            for transaction in transactions
        ]
    }


@router.get("/events")
def list_events(db: Session = Depends(get_db)):
    events = (
        db.query(PaymentEvent).order_by(PaymentEvent.received_at.desc()).limit(200).all()
    )
    return {
        "items": [
            {
                "event_row_id": event.event_row_id,
                "provider": event.provider,
                "event_id": event.event_id,
                "event_type": event.event_type,
                "order_ref": event.order_ref,
                "signature_received": event.signature_received,
                "signature_valid": event.signature_valid,
                "raw_payload": event.raw_payload,
                "process_status": event.process_status,
                "error_detail": event.error_detail,
                "received_at": event.received_at,
            }
            for event in events
        ]
    }
