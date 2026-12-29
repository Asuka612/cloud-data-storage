import hashlib
import hmac
import time
from urllib.parse import urlencode, urlsplit, urlunsplit

_MOBILE_QR_CONTEXT = b"cloudpay-mobile-qr-v1"


def verify_request_signature(
    secret: str,
    timestamp: str | None,
    signature: str | None,
    raw_body: bytes,
    tolerance_seconds: int = 300,
) -> bool:
    if not secret or not timestamp or not signature:
        return False
    try:
        request_time = int(timestamp)
    except (TypeError, ValueError):
        return False
    if abs(time.time() - request_time) > tolerance_seconds:
        return False

    # Chữ ký bao phủ đúng timestamp và byte gốc của request để tránh sửa nội dung.
    try:
        signed_bytes = timestamp.encode("ascii") + b"." + raw_body
    except UnicodeEncodeError:
        return False
    expected = hmac.new(secret.encode("utf-8"), signed_bytes, hashlib.sha256).hexdigest()
    try:
        supplied = signature.strip().lower().encode("ascii")
    except UnicodeEncodeError:
        return False
    return hmac.compare_digest(expected.encode("ascii"), supplied)


def sign_payload(secret: str, timestamp: str, payload: bytes) -> str:
    signed_bytes = timestamp.encode("ascii") + b"." + payload
    return hmac.new(secret.encode("utf-8"), signed_bytes, hashlib.sha256).hexdigest()


def _mobile_signing_key(secret: str) -> bytes:
    # Dẫn xuất khóa phụ riêng cho URL QR để tách biệt khỏi chữ ký API liên dịch vụ.
    return hmac.new(secret.encode("utf-8"), _MOBILE_QR_CONTEXT, hashlib.sha256).digest()


def sign_mobile_token(secret: str, session_id: str, expires_at_ts: int) -> str:
    message = f"{session_id}:{expires_at_ts}".encode("utf-8")
    return hmac.new(_mobile_signing_key(secret), message, hashlib.sha256).hexdigest()


def verify_mobile_token(
    secret: str,
    session_id: str,
    expires_at_ts: int,
    token: str | None,
) -> bool:
    if not secret or not token:
        return False
    expected = sign_mobile_token(secret, session_id, expires_at_ts)
    try:
        supplied = token.strip().lower().encode("ascii")
    except UnicodeEncodeError:
        return False
    return hmac.compare_digest(expected.encode("ascii"), supplied)


def url_host(url: str) -> str | None:
    if not isinstance(url, str) or not url or any(
        character.isspace() or ord(character) < 32 for character in url
    ):
        return None
    try:
        parsed = urlsplit(url)
        hostname = parsed.hostname
        _ = parsed.port
    except (TypeError, ValueError):
        return None
    if (
        parsed.scheme.lower() not in {"http", "https"}
        or not parsed.netloc
        or not hostname
        or parsed.username is not None
        or parsed.password is not None
    ):
        return None
    return hostname.lower().rstrip(".")


def validate_allowed_url(
    url: str,
    allowed_hosts: frozenset[str],
    expected_host: str | None = None,
) -> bool:
    hostname = url_host(url)
    if hostname is None:
        return False
    normalized_allowed_hosts = {host.lower().rstrip(".") for host in allowed_hosts}
    return hostname in normalized_allowed_hosts and (
        expected_host is None or hostname == expected_host.lower().rstrip(".")
    )


def make_return_url(return_url: str, invoice_id: str) -> str:
    parsed = urlsplit(return_url)
    return urlunsplit((parsed.scheme, parsed.netloc, parsed.path, urlencode({"invoice_id": invoice_id}), ""))