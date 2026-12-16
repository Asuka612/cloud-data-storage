from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import inspect, text


BACKEND_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BACKEND_DIR / ".env")
sys.path.insert(0, str(BACKEND_DIR))

from app.database.connection import engine  # noqa: E402


def create_database_backup() -> Path:
    backup_dir = Path(os.environ["LOCALAPPDATA"]) / "CloudDataStorage" / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    backup_path = backup_dir / (
        f"cloud_storage_before_user_sync_{datetime.now():%Y%m%d_%H%M%S_%f}.sql"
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
    if "users" not in inspector.get_table_names() or "files" not in inspector.get_table_names():
        raise RuntimeError("Expected legacy users and files tables were not found.")

    user_columns = {column["name"] for column in inspector.get_columns("users")}
    required_legacy_columns = {
        "id",
        "username",
        "email",
        "hashed_password",
        "role",
        "is_active",
        "created_at",
    }
    if missing := required_legacy_columns - user_columns:
        raise RuntimeError(
            "The users table does not match the supported legacy schema; "
            f"missing columns: {', '.join(sorted(missing))}"
        )

    with engine.connect() as connection:
        duplicates = connection.execute(
            text(
                "SELECT COUNT(*) FROM ("
                "SELECT email FROM users GROUP BY email HAVING COUNT(*) > 1"
                ") AS duplicate_emails"
            )
        ).scalar_one()
        unsupported_roles = connection.execute(
            text("SELECT COUNT(*) FROM users WHERE LOWER(role) NOT IN ('user', 'admin')")
        ).scalar_one()
        inconsistent_ids = 0
        if "user_id" in user_columns:
            inconsistent_ids = connection.execute(
                text("SELECT COUNT(*) FROM users WHERE user_id IS NOT NULL AND user_id <> id")
            ).scalar_one()

    if duplicates:
        raise RuntimeError("Cannot migrate: duplicate user emails exist.")
    if unsupported_roles:
        raise RuntimeError("Cannot migrate: users contain roles other than USER or ADMIN.")
    if inconsistent_ids:
        raise RuntimeError("Cannot migrate: existing user_id values do not match legacy IDs.")

    backup_path = create_database_backup()
    print(f"Database backup created: {backup_path}")

    inspector = inspect(engine)
    user_columns = {column["name"] for column in inspector.get_columns("users")}
    new_columns = {
        "user_id": "VARCHAR(36) NULL",
        "password_hash": "VARCHAR(255) NULL",
        "status": "VARCHAR(20) NULL",
        "updated_at": "DATETIME NULL",
    }
    with engine.begin() as connection:
        for column, definition in new_columns.items():
            if column not in user_columns:
                connection.exec_driver_sql(
                    f"ALTER TABLE users ADD COLUMN `{column}` {definition}"
                )

        connection.execute(
            text(
                "UPDATE users SET user_id = id "
                "WHERE user_id IS NULL OR user_id = ''"
            )
        )
        connection.execute(
            text(
                "UPDATE users SET password_hash = hashed_password "
                "WHERE password_hash IS NULL OR password_hash = ''"
            )
        )
        connection.execute(
            text(
                "UPDATE users SET status = CASE WHEN is_active = 1 "
                "THEN 'active' ELSE 'locked' END "
                "WHERE status IS NULL OR status = ''"
            )
        )
        connection.execute(
            text("UPDATE users SET updated_at = created_at WHERE updated_at IS NULL")
        )
        connection.execute(text("UPDATE users SET role = LOWER(role)"))

    with engine.connect() as connection:
        incomplete = connection.execute(
            text(
                "SELECT COUNT(*) FROM users "
                "WHERE user_id IS NULL OR password_hash IS NULL "
                "OR status IS NULL OR updated_at IS NULL"
            )
        ).scalar_one()
    if incomplete:
        raise RuntimeError("Migration stopped: some user records could not be backfilled.")

    with engine.begin() as connection:
        connection.exec_driver_sql(
            "ALTER TABLE users MODIFY COLUMN user_id VARCHAR(36) NOT NULL"
        )
        connection.exec_driver_sql(
            "ALTER TABLE users MODIFY COLUMN password_hash VARCHAR(255) NOT NULL"
        )
        connection.exec_driver_sql(
            "ALTER TABLE users MODIFY COLUMN status VARCHAR(20) NOT NULL"
        )
        connection.exec_driver_sql(
            "ALTER TABLE users MODIFY COLUMN updated_at DATETIME NOT NULL"
        )

    inspector = inspect(engine)
    unique_user_id_index = any(
        index["unique"] and index["column_names"] == ["user_id"]
        for index in inspector.get_indexes("users")
    )
    if not unique_user_id_index:
        with engine.begin() as connection:
            connection.exec_driver_sql(
                "CREATE UNIQUE INDEX uq_users_user_id ON users (user_id)"
            )

    inspector = inspect(engine)
    user_id_foreign_key = any(
        foreign_key["referred_table"] == "users"
        and foreign_key["constrained_columns"] == ["user_id"]
        and foreign_key["referred_columns"] == ["user_id"]
        for foreign_key in inspector.get_foreign_keys("files")
    )
    if not user_id_foreign_key:
        with engine.begin() as connection:
            connection.exec_driver_sql(
                "ALTER TABLE files ADD CONSTRAINT fk_files_user_id_users_user_id "
                "FOREIGN KEY (user_id) REFERENCES users (user_id)"
            )

    with engine.connect() as connection:
        rows = connection.execute(text("SELECT COUNT(*) FROM users")).scalar_one()
        invalid_file_owners = connection.execute(
            text(
                "SELECT COUNT(*) FROM files f "
                "LEFT JOIN users u ON u.user_id = f.user_id "
                "WHERE u.user_id IS NULL"
            )
        ).scalar_one()
    if invalid_file_owners:
        raise RuntimeError("Migration stopped: some files have no matching user.")

    print(f"User schema synchronized; verified {rows} users and all file owners.")


if __name__ == "__main__":
    migrate()
