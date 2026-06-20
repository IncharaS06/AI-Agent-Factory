from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Pattern
from app.db.repositories.base import BaseRepository


class PatternRepository(BaseRepository[Pattern]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session=session, model=Pattern)

    async def create_pattern(
        self,
        *,
        name: str,
        intent: str,
        structure: str,
        when_to_use: str,
        when_not_to_use: str,
        prerequisites: str,
        references: list[str],
        tags: list[str],
        source: str,
    ) -> Pattern:
        pattern = Pattern(
            name=name,
            intent=intent,
            structure=structure,
            when_to_use=when_to_use,
            when_not_to_use=when_not_to_use,
            prerequisites=prerequisites,
            references_json=references,
            tags_json=tags,
            source=source,
        )
        self.session.add(pattern)
        await self.session.flush()
        return pattern

    async def list_active(self) -> list[Pattern]:
        result = await self.session.execute(
            select(Pattern)
            .where(Pattern.deleted_at.is_(None))
            .order_by(Pattern.name.asc()),
        )
        return list(result.scalars().all())

    async def get_active(self, pattern_id: str) -> Pattern | None:
        result = await self.session.execute(
            select(Pattern).where(Pattern.id == pattern_id, Pattern.deleted_at.is_(None)),
        )
        return result.scalar_one_or_none()

    async def get_active_by_name(self, name: str) -> Pattern | None:
        result = await self.session.execute(
            select(Pattern).where(Pattern.name == name, Pattern.deleted_at.is_(None)),
        )
        return result.scalar_one_or_none()

    async def update_pattern(
        self,
        pattern: Pattern,
        *,
        name: str | None = None,
        intent: str | None = None,
        structure: str | None = None,
        when_to_use: str | None = None,
        when_not_to_use: str | None = None,
        prerequisites: str | None = None,
        references: list[str] | None = None,
        tags: list[str] | None = None,
        source: str | None = None,
    ) -> Pattern:
        if name is not None:
            pattern.name = name
        if intent is not None:
            pattern.intent = intent
        if structure is not None:
            pattern.structure = structure
        if when_to_use is not None:
            pattern.when_to_use = when_to_use
        if when_not_to_use is not None:
            pattern.when_not_to_use = when_not_to_use
        if prerequisites is not None:
            pattern.prerequisites = prerequisites
        if references is not None:
            pattern.references_json = references
        if tags is not None:
            pattern.tags_json = tags
        if source is not None:
            pattern.source = source
        pattern.version += 1
        await self.session.flush()
        return pattern

    async def soft_delete(self, pattern: Pattern) -> None:
        pattern.deleted_at = datetime.now(UTC)
        await self.session.flush()
