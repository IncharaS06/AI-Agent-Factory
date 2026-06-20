import logging

from app.db.repositories.patterns import PatternRepository
from app.db.session import get_sessionmaker
from app.seeds.canonical_patterns import CANONICAL_PATTERNS
from app.services.pattern_kb import PatternKBService

logger = logging.getLogger(__name__)


async def seed_canonical_patterns() -> int:
    async_session = get_sessionmaker()
    created_count = 0
    async with async_session() as session:
        repo = PatternRepository(session)
        service = PatternKBService(session)
        for payload in CANONICAL_PATTERNS:
            existing = await repo.get_active_by_name(payload.name)
            if existing is not None:
                continue
            await service.create(payload)
            created_count += 1
        await session.commit()
    logger.info("canonical_patterns_seeded", extra={"created_count": created_count})
    return created_count
