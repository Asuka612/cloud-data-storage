import os

from app.services.payment.base import PaymentProvider
from app.services.payment.cloudpay_client import CloudPayClient


def get_payment_provider() -> PaymentProvider:
    provider = os.getenv("PAYMENT_PROVIDER", "cloudpay").strip().lower()
    if provider == "cloudpay":
        return CloudPayClient()
    raise RuntimeError(f"Nhà cung cấp thanh toán chưa được hỗ trợ: {provider}")
