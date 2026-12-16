from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.auth import get_current_user
from app.models.billing import Invoice, PaymentTransaction, Plan, Subscription
from app.models.user import User
from app.services.billing_service import expire_old_subscriptions
from app.schemas.billing import (
    CreateSubscriptionRequest,
    CreateSubscriptionResponse,
    CurrentSubscriptionResponse,
    InvoiceResponse,
    MockPaymentRequest,
    MockPaymentResponse,
    PlanResponse,
    SubscriptionResponse,
    TransactionResponse,
)

router = APIRouter(prefix="/api/billing", tags=["Billing"])


def get_pending_subscription(db: Session, user_id: str) -> Subscription | None:
    return (
        db.query(Subscription)
        .filter(
            Subscription.user_id == user_id,
            Subscription.status == "PENDING",
        )
        .first()
    )


@router.get("/plans", response_model=list[PlanResponse])
def list_plans(db: Session = Depends(get_db)):
    return (
        db.query(Plan)
        .filter(Plan.is_active.is_(True))
        .order_by(Plan.price.asc())
        .all()
    )


@router.get(
    "/subscriptions/me",
    response_model=CurrentSubscriptionResponse | None,
)
def get_my_subscription(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    expire_old_subscriptions(db, current_user.user_id)

    subscription = (
        db.query(Subscription)
        .filter(
            Subscription.user_id == current_user.user_id,
            Subscription.status == "ACTIVE",
        )
        .order_by(Subscription.start_date.desc())
        .first()
    )
    if subscription is None:
        return None

    plan = db.get(Plan, subscription.plan_id)
    if plan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy gói của đăng ký hiện tại",
        )

    return {"subscription": subscription, "plan": plan}


@router.post(
    "/subscriptions",
    response_model=CreateSubscriptionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_subscription(
    payload: CreateSubscriptionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    expire_old_subscriptions(db, current_user.user_id)

    plan = db.get(Plan, payload.plan_id)
    if plan is None or not plan.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy gói dịch vụ đang hoạt động",
        )

    if get_pending_subscription(db, current_user.user_id):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bạn đang có một yêu cầu thanh toán chưa hoàn tất",
        )

    active_subscription = (
        db.query(Subscription)
        .filter(
            Subscription.user_id == current_user.user_id,
            Subscription.status == "ACTIVE",
        )
        .order_by(Subscription.start_date.desc())
        .first()
    )

    if active_subscription is not None:
        active_plan = db.get(Plan, active_subscription.plan_id)
        if active_plan is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Không tìm thấy gói hiện tại",
            )

        if plan.price <= active_plan.price:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Chỉ có thể đăng ký gói có mức giá cao hơn gói hiện tại",
            )

    now = datetime.utcnow()
    subscription = Subscription(
        user_id=current_user.user_id,
        plan_id=plan.id,
        status="ACTIVE" if plan.price == 0 else "PENDING",
        start_date=now if plan.price == 0 else None,
        end_date=None,
    )
    db.add(subscription)

    invoice = None
    if plan.price > 0:
        db.flush()
        invoice = Invoice(
            user_id=current_user.user_id,
            subscription_id=subscription.id,
            amount=plan.price,
            status="UNPAID",
        )
        db.add(invoice)

    db.commit()
    db.refresh(subscription)
    if invoice is not None:
        db.refresh(invoice)

    return {"subscription": subscription, "invoice": invoice}


@router.post(
    "/invoices/{invoice_id}/mock-payment",
    response_model=MockPaymentResponse,
)
def make_mock_payment(
    invoice_id: str,
    payload: MockPaymentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    invoice = (
        db.query(Invoice)
        .filter(
            Invoice.id == invoice_id,
            Invoice.user_id == current_user.user_id,
        )
        .first()
    )
    if invoice is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy hóa đơn",
        )

    if invoice.status == "PAID":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Hóa đơn này đã được thanh toán",
        )
    if invoice.status != "UNPAID":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Hóa đơn không thể thanh toán",
        )

    subscription = db.get(Subscription, invoice.subscription_id)
    if subscription is None or subscription.status != "PENDING":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Đăng ký này không còn chờ thanh toán",
        )

    plan = db.get(Plan, subscription.plan_id)
    if plan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy gói dịch vụ",
        )

    expire_old_subscriptions(db, current_user.user_id)

    transaction_status = payload.result.upper()
    transaction = PaymentTransaction(
        invoice_id=invoice.id,
        amount=invoice.amount,
        payment_method="mock",
        status=transaction_status,
    )
    db.add(transaction)

    if payload.result == "success":
        now = datetime.utcnow()

        active_subscriptions = (
            db.query(Subscription)
            .filter(
                Subscription.user_id == current_user.user_id,
                Subscription.status == "ACTIVE",
            )
            .all()
        )
        for old_subscription in active_subscriptions:
            old_subscription.status = "CANCELLED"
            old_subscription.end_date = now

        subscription.status = "ACTIVE"
        subscription.start_date = now
        if plan.duration_days > 0:
            subscription.end_date = now + timedelta(days=plan.duration_days)
        else:
            subscription.end_date = None
        invoice.status = "PAID"
    else:
        invoice.status = "FAILED"
        subscription.status = "FAILED"

    db.commit()
    db.refresh(transaction)
    db.refresh(invoice)
    db.refresh(subscription)

    return {
        "transaction": transaction,
        "invoice": invoice,
        "subscription": subscription,
    }


@router.post(
    "/invoices/{invoice_id}/cancel",
    status_code=status.HTTP_200_OK,
)
def cancel_checkout(
    invoice_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    invoice = (
        db.query(Invoice)
        .filter(
            Invoice.id == invoice_id,
            Invoice.user_id == current_user.user_id,
        )
        .first()
    )
    if invoice is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy hóa đơn",
        )

    subscription = db.get(Subscription, invoice.subscription_id)
    if invoice.status != "UNPAID" or subscription is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Thanh toán này không còn chờ xử lý",
        )
    if subscription.status != "PENDING":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Đăng ký này không còn chờ thanh toán",
        )

    existing_transaction = (
        db.query(PaymentTransaction)
        .filter(PaymentTransaction.invoice_id == invoice.id)
        .first()
    )

    if existing_transaction is None:
        db.delete(invoice)
        db.flush()
        db.delete(subscription)
    else:
        invoice.status = "FAILED"
        subscription.status = "CANCELLED"

    db.commit()

    return {"message": "Đã đóng mô phỏng thanh toán"}


@router.get("/invoices", response_model=list[InvoiceResponse])
def list_my_invoices(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(Invoice)
        .filter(Invoice.user_id == current_user.user_id)
        .order_by(Invoice.created_at.desc())
        .all()
    )


@router.get("/transactions", response_model=list[TransactionResponse])
def list_my_transactions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(PaymentTransaction)
        .join(Invoice, PaymentTransaction.invoice_id == Invoice.id)
        .filter(Invoice.user_id == current_user.user_id)
        .order_by(PaymentTransaction.created_at.desc())
        .all()
    )
