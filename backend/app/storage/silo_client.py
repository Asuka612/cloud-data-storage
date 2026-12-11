import os
from pathlib import Path

from dotenv import load_dotenv
from minio import Minio

BACKEND_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BACKEND_DIR / ".env")


S3_ENDPOINT = os.getenv("S3_ENDPOINT")
S3_ACCESS_KEY = os.getenv("S3_ACCESS_KEY")
S3_SECRET_KEY = os.getenv("S3_SECRET_KEY")
S3_BUCKET = os.getenv("S3_BUCKET")

S3_SECURE = os.getenv("S3_SECURE", "false").lower() == "true"


if not all([S3_ENDPOINT, S3_ACCESS_KEY, S3_SECRET_KEY, S3_BUCKET]):
    raise RuntimeError("Silo configuration is incomplete!")


# Khởi tạo S3-compatible client
silo_client = Minio(
    endpoint=S3_ENDPOINT,
    access_key=S3_ACCESS_KEY,
    secret_key=S3_SECRET_KEY,
    secure=S3_SECURE
)


def check_storage_connection():
    if not silo_client.bucket_exists(S3_BUCKET):
        raise RuntimeError(f"Bucket '{S3_BUCKET}' does not exist!")

    return f"Connected to Silo. Bucket '{S3_BUCKET}' is ready."