from abc import ABC, abstractmethod


class PaymentProvider(ABC):
    @abstractmethod
    def create_session(self, payload: dict, idempotency_key: str) -> dict:
        raise NotImplementedError

    @abstractmethod
    def verify_webhook(
        self, timestamp: str | None, signature: str | None, raw_body: bytes
    ) -> bool:
        raise NotImplementedError
