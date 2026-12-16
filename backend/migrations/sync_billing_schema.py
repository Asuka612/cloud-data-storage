import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import inspect


BACKEND_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BACKEND_DIR / ".env")
sys.path.insert(0, str(BACKEND_DIR))

from app.database.connection import engine  # noqa: E402


def create_database_backup() -> Path:
    backup_dir = Path(os.environ["LOCALAPPDATA"]) / "CloudDataStorage" / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    backup_path = backup_dir / (
        f"cloud_storage_before_billing_sync_{datetime.now():%Y%m%d_%H%M%S_%f}.sql"
    )

    command = [
        "docker",
        "exec",
        "cloud-storage-mysql",
        "sh",
        "-c",
        'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysqldump '
        "--single-transaction --no-tablespaces -uroot cloud_storage",
    ]
    with backup_path.open("wb") as backup_file:
        subprocess.run(command, stdout=backup_file, check=True)

    if backup_path.stat().st_size == 0:
        raise RuntimeError(f"Database backup is empty: {backup_path}")

    return backup_path


def migrate() -> None:
    inspector = inspect(engine)
    if "transactions" not in inspector.get_table_names():
        raise RuntimeError("The transactions table was not found.")

    status_column = next(
        column
        for column in inspector.get_columns("transactions")
        if column["name"] == "status"
    )
    status_length = status_column["type"].length

    if status_length >= 9:
        print("Transaction status column is already wide enough.")
        return

    backup_path = create_database_backup()
    print(f"Database backup created: {backup_path}")

    with engine.begin() as connection:
        connection.exec_driver_sql(
            "ALTER TABLE transactions "
            "MODIFY COLUMN status VARCHAR(9) NOT NULL DEFAULT 'PENDING'"
        )

    print("Transaction status column expanded to support CANCELLED.")


if __name__ == "__main__":
    migrate()
