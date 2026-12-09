import csv
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.config import settings
from src.db.database import Base
from src.services.auth_service import authenticate_user, register_user, verify_session_token


@pytest.mark.asyncio
async def test_register_login_and_csv_persistence(tmp_path, monkeypatch):
    csv_file = tmp_path / "users.csv"
    monkeypatch.setattr(settings, "USERS_CSV_PATH", str(csv_file))

    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with Session() as db:
        # 1. Register new user
        reg = await register_user(db, "Yash", "yash@example.com", "secret123", "judge")
        assert reg["user"]["email"] == "yash@example.com"
        assert verify_session_token(reg["token"])["email"] == "yash@example.com"

        # 2. Verify CSV has the saved record (hashed password, not plaintext)
        with csv_file.open("r", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == 1
        assert rows[0]["name"] == "Yash"
        assert rows[0]["email"] == "yash@example.com"
        assert rows[0]["password_hash"] != "secret123"

        # 3. Duplicate email registration must fail
        with pytest.raises(ValueError):
            await register_user(db, "Other", "yash@example.com", "otherpass")

        # 4. Same email + wrong password must fail login
        bad = await authenticate_user(db, "yash@example.com", "wrongpass")
        assert bad is None

        # 5. Same email + correct password succeeds
        good = await authenticate_user(db, "yash@example.com", "secret123")
        assert good is not None
        assert good["user"]["name"] == "Yash"

    await engine.dispose()
