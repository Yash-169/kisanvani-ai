import base64
import csv
import hashlib
import hmac
import json
import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.db.models import User

CSV_HEADERS = ["name", "email", "password_hash", "role", "created_at"]


def hash_password(password: str, salt: str | None = None) -> str:
    """Hash a password using PBKDF2-HMAC-SHA256 with a random salt."""
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000
    ).hex()
    return f"{salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored 'salt$digest' hash."""
    if "$" not in stored_hash:
        return False
    salt, _ = stored_hash.split("$", 1)
    candidate = hash_password(password, salt=salt)
    return hmac.compare_digest(candidate, stored_hash)


def _ensure_csv_exists(csv_path: Path) -> None:
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    if not csv_path.exists():
        with csv_path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(CSV_HEADERS)


def read_users_csv(csv_path: Path | None = None) -> list[dict[str, str]]:
    """Read all user rows from database/users.csv."""
    path = csv_path or Path(settings.USERS_CSV_PATH)
    _ensure_csv_exists(path)
    with path.open("r", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def append_user_csv(
    name: str,
    email: str,
    password_hash: str,
    role: str,
    created_at: str,
    csv_path: Path | None = None,
) -> None:
    """Append a newly registered user row to database/users.csv."""
    path = csv_path or Path(settings.USERS_CSV_PATH)
    _ensure_csv_exists(path)
    with path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([name, email, password_hash, role, created_at])


def create_session_token(user: dict[str, Any]) -> str:
    """Create a signed HMAC session token for the authenticated user."""
    payload = json.dumps(
        {"email": user["email"], "name": user["name"], "role": user["role"]},
        separators=(",", ":"),
    ).encode("utf-8")
    b64_payload = base64.urlsafe_b64encode(payload).decode("ascii")
    sig = hmac.new(
        settings.AUTH_SECRET.encode("utf-8"), b64_payload.encode("ascii"), hashlib.sha256
    ).hexdigest()
    return f"{b64_payload}.{sig}"


def verify_session_token(token: str) -> dict[str, Any] | None:
    """Verify a signed session token and return the user payload if valid."""
    if not token or "." not in token:
        return None
    b64_payload, sig = token.split(".", 1)
    expected_sig = hmac.new(
        settings.AUTH_SECRET.encode("utf-8"), b64_payload.encode("ascii"), hashlib.sha256
    ).hexdigest()
    if not hmac.compare_digest(sig, expected_sig):
        return None
    try:
        raw = base64.urlsafe_b64decode(b64_payload.encode("ascii"))
        return json.loads(raw.decode("utf-8"))
    except Exception:
        return None


async def register_user(
    db: AsyncSession, name: str, email: str, password: str, role: str = "judge"
) -> dict[str, Any]:
    """Register a user in both SQLite and database/users.csv, rejecting duplicate emails."""
    clean_email = email.strip().lower()
    clean_name = name.strip()

    existing_db = await db.execute(select(User).where(User.email == clean_email))
    if existing_db.scalar_one_or_none():
        raise ValueError("An account with this email already exists.")

    csv_rows = read_users_csv()
    if any((r.get("email") or "").strip().lower() == clean_email for r in csv_rows):
        raise ValueError("An account with this email already exists.")

    pw_hash = hash_password(password)
    now_iso = datetime.now(timezone.utc).isoformat()

    user = User(name=clean_name, email=clean_email, password_hash=pw_hash, role=role)
    db.add(user)
    await db.commit()
    await db.refresh(user)

    append_user_csv(clean_name, clean_email, pw_hash, role, now_iso)

    user_data = {"id": user.id, "name": user.name, "email": user.email, "role": user.role}
    return {"user": user_data, "token": create_session_token(user_data)}


async def authenticate_user(
    db: AsyncSession, email: str, password: str
) -> dict[str, Any] | None:
    """Verify email and password against SQLite and database/users.csv."""
    clean_email = email.strip().lower()

    res = await db.execute(select(User).where(User.email == clean_email))
    db_user = res.scalar_one_or_none()
    if db_user:
        if not verify_password(password, db_user.password_hash):
            return None
        user_data = {
            "id": db_user.id,
            "name": db_user.name,
            "email": db_user.email,
            "role": db_user.role,
        }
        return {"user": user_data, "token": create_session_token(user_data)}

    # Fallback check in database/users.csv (and sync into SQLite if valid)
    for row in read_users_csv():
        if (row.get("email") or "").strip().lower() == clean_email:
            if not verify_password(password, row.get("password_hash", "")):
                return None
            synced = User(
                name=row.get("name", "User"),
                email=clean_email,
                password_hash=row["password_hash"],
                role=row.get("role", "judge"),
            )
            db.add(synced)
            await db.commit()
            await db.refresh(synced)
            user_data = {
                "id": synced.id,
                "name": synced.name,
                "email": synced.email,
                "role": synced.role,
            }
            return {"user": user_data, "token": create_session_token(user_data)}

    return None
