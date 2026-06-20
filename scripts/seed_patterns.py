import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.init_db import init_db
from app.services.pattern_seeder import seed_canonical_patterns


async def main() -> None:
    await init_db()
    created_count = await seed_canonical_patterns()
    print(f"Canonical patterns seeded. Created: {created_count}")


if __name__ == "__main__":
    asyncio.run(main())
