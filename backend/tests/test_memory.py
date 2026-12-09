import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.db.database import Base
from src.services.memory_service import extract_and_update_farmer, get_or_create_farmer


@pytest.mark.asyncio
async def test_get_or_create_farmer_and_recall():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with Session() as db:
        f1 = await get_or_create_farmer(db, "+919999900000")
        f1.name = "Suresh"
        await db.commit()

        f2 = await get_or_create_farmer(db, "+919999900000")
        assert f2.id == f1.id
        assert f2.name == "Suresh"

        updated, summary = await extract_and_update_farmer(
            db, f2, [{"speaker": "farmer", "text": "Hello"}], "hi"
        )
        assert updated.preferred_language == "hi"
        assert "consultation" in summary.lower() or len(summary) > 0

    await engine.dispose()
