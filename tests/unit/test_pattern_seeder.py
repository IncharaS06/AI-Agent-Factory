import pytest

from app.db.repositories.patterns import PatternRepository
from app.db.session import get_sessionmaker
from app.seeds.canonical_patterns import CANONICAL_PATTERNS
from app.services.pattern_seeder import seed_canonical_patterns


@pytest.mark.asyncio
async def test_seed_canonical_patterns_is_idempotent():
    first_count = await seed_canonical_patterns()
    second_count = await seed_canonical_patterns()

    async_session = get_sessionmaker()
    async with async_session() as session:
        patterns = await PatternRepository(session).list_active()

    names = {pattern.name for pattern in patterns}
    expected_names = {pattern.name for pattern in CANONICAL_PATTERNS}

    assert first_count >= 0
    assert second_count == 0
    assert expected_names.issubset(names)
