import os
from dataclasses import dataclass

from app.security import url_host


def _as_bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    database_url: str
    api_secret: str
    webhook_secret: str
    public_base_url: str
    backend_public_url: str
    frontend_public_url: str
    allowed_return_hosts: frozenset[str]
    demo_mode_enabled: bool
    port: int

    @classmethod
    def from_env(cls) -> "Settings":
        allowed_hosts = os.getenv("ALLOWED_RETURN_HOSTS", "")
        return cls(
            database_url=os.getenv("GATEWAY_DATABASE_URL", "sqlite:///./cloudpay-gateway.db"),
            api_secret=os.getenv("CLOUDPAY_API_SECRET", ""),
            webhook_secret=os.getenv("CLOUDPAY_WEBHOOK_SECRET", ""),
            public_base_url=os.getenv("PUBLIC_BASE_URL", "https://payments.example.edu").rstrip("/"),
            backend_public_url=os.getenv("BACKEND_PUBLIC_URL", "https://api.example.edu"),
            frontend_public_url=os.getenv("FRONTEND_PUBLIC_URL", "https://cloudvault.example.edu"),
            allowed_return_hosts=frozenset(
                host.strip().lower().rstrip(".")
                for host in (
                    allowed_hosts or "api.example.edu,cloudvault.example.edu"
                ).split(",")
                if host.strip()
            ),
            demo_mode_enabled=_as_bool(os.getenv("DEMO_MODE_ENABLED", "false")),
            port=int(os.getenv("PORT", "8080")),
        )


settings = Settings.from_env()


def validate_startup_settings() -> None:
    for name, value in (
        ("PUBLIC_BASE_URL", settings.public_base_url),
        ("BACKEND_PUBLIC_URL", settings.backend_public_url),
        ("FRONTEND_PUBLIC_URL", settings.frontend_public_url),
    ):
        if url_host(value) is None:
            raise RuntimeError(f"{name} must be an absolute HTTP or HTTPS URL")

    for name, value in (
        ("BACKEND_PUBLIC_URL", settings.backend_public_url),
        ("FRONTEND_PUBLIC_URL", settings.frontend_public_url),
    ):
        hostname = url_host(value)
        if hostname not in settings.allowed_return_hosts:
            raise RuntimeError(f"{name} host must be included in ALLOWED_RETURN_HOSTS")
