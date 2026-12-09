import asyncio
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from ai.rag import AgriKnowledgeBase  # noqa: E402
from src.db.database import AsyncSessionLocal, init_db  # noqa: E402
from src.services.memory_service import get_or_create_farmer  # noqa: E402


async def seed_all() -> None:
    await init_db()
    kb = AgriKnowledgeBase()
    count = kb.seed_from_file()
    print(f"Seeded {count} agricultural advisories into ChromaDB.")

    async with AsyncSessionLocal() as db:
        farmer = await get_or_create_farmer(db, "+919876543210")
        if not farmer.name:
            farmer.name = "Ramesh Patil"
            farmer.village = "Pimpalgaon"
            farmer.district = "Nashik"
            farmer.state = "Maharashtra"
            farmer.crops = ["cotton", "onion"]
            farmer.preferred_language = "mr"
            await db.commit()
            print("Seeded sample returning farmer: Ramesh Patil (+919876543210).")
        else:
            print("Sample farmer already exists.")


if __name__ == "__main__":
    asyncio.run(seed_all())
