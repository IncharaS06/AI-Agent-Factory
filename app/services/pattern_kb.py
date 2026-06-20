from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import APIError
from app.db.models import Pattern
from app.db.repositories.patterns import PatternRepository
from app.schemas.patterns import (
    PatternCreateRequest,
    PatternResponse,
    PatternSearchResult,
    PatternUpdateRequest,
)
from app.services.vector_store import PatternForIndex, PatternVectorStore


def to_pattern_response(pattern: Pattern) -> PatternResponse:
    return PatternResponse(
        id=pattern.id,
        name=pattern.name,
        intent=pattern.intent,
        structure=pattern.structure,
        when_to_use=pattern.when_to_use,
        when_not_to_use=pattern.when_not_to_use,
        prerequisites=pattern.prerequisites,
        references=list(pattern.references_json or []),
        tags=list(pattern.tags_json or []),
        source=pattern.source,
        version=pattern.version,
    )


def pattern_to_index(pattern: Pattern) -> PatternForIndex:
    return PatternForIndex(
        pattern_id=pattern.id,
        name=pattern.name,
        intent=pattern.intent,
        structure=pattern.structure,
        when_to_use=pattern.when_to_use,
        tags=list(pattern.tags_json or []),
        source=pattern.source,
    )


class PatternKBService:
    def __init__(
        self,
        session: AsyncSession,
        vector_store: PatternVectorStore | None = None,
    ) -> None:
        self.session = session
        self.repo = PatternRepository(session)
        self.vector_store = vector_store or PatternVectorStore()

    async def create(self, payload: PatternCreateRequest) -> Pattern:
        existing = await self.repo.get_active_by_name(payload.name)
        if existing is not None:
            raise APIError(
                code="pattern_already_exists",
                message="Pattern already exists",
                status_code=409,
            )
        pattern = await self.repo.create_pattern(
            name=payload.name,
            intent=payload.intent,
            structure=payload.structure,
            when_to_use=payload.when_to_use,
            when_not_to_use=payload.when_not_to_use,
            prerequisites=payload.prerequisites,
            references=payload.references,
            tags=payload.tags,
            source=payload.source,
        )
        self.vector_store.upsert_patterns([pattern_to_index(pattern)])
        return pattern

    async def bulk_create(self, payloads: list[PatternCreateRequest]) -> list[Pattern]:
        created: list[Pattern] = []
        for payload in payloads:
            existing = await self.repo.get_active_by_name(payload.name)
            if existing is not None:
                created.append(existing)
                continue
            created.append(await self.create(payload))
        return created

    async def update(self, pattern: Pattern, payload: PatternUpdateRequest) -> Pattern:
        if payload.name is not None and payload.name != pattern.name:
            existing = await self.repo.get_active_by_name(payload.name)
            if existing is not None:
                raise APIError(
                    code="pattern_already_exists",
                    message="Pattern already exists",
                    status_code=409,
                )
        updated = await self.repo.update_pattern(
            pattern,
            name=payload.name,
            intent=payload.intent,
            structure=payload.structure,
            when_to_use=payload.when_to_use,
            when_not_to_use=payload.when_not_to_use,
            prerequisites=payload.prerequisites,
            references=payload.references,
            tags=payload.tags,
            source=payload.source,
        )
        self.vector_store.upsert_patterns([pattern_to_index(updated)])
        return updated

    async def search(
        self,
        *,
        query: str,
        tags: list[str],
        top_k: int,
    ) -> list[PatternSearchResult]:
        hits = self.vector_store.search_patterns(query=query, tags=tags, top_k=top_k)
        results: list[PatternSearchResult] = []
        for hit in hits:
            pattern = await self.repo.get_active(hit.pattern_id)
            if pattern is None:
                continue
            results.append(
                PatternSearchResult(
                    id=pattern.id,
                    name=pattern.name,
                    score=hit.score,
                    matched_fields=hit.matched_fields,
                    pattern=to_pattern_response(pattern),
                ),
            )
        return results
