from typing import Annotated

from fastapi import APIRouter, Body, Response, status

from app.api.deps import CurrentUser, DbSession
from app.core.errors import APIError
from app.db.repositories.patterns import PatternRepository
from app.schemas.patterns import (
    PatternCreateRequest,
    PatternListResponse,
    PatternResponse,
    PatternSearchRequest,
    PatternSearchResponse,
    PatternUpdateRequest,
)
from app.services.pattern_kb import PatternKBService, to_pattern_response

router = APIRouter(prefix="/patterns", tags=["patterns"])


@router.post("", response_model=PatternResponse, status_code=status.HTTP_201_CREATED)
async def create_pattern(
    payload: PatternCreateRequest,
    session: DbSession,
    _current_user: CurrentUser,
) -> PatternResponse:
    pattern = await PatternKBService(session).create(payload)
    await session.commit()
    return to_pattern_response(pattern)


@router.post("/bulk", response_model=PatternListResponse, status_code=status.HTTP_201_CREATED)
async def bulk_create_patterns(
    session: DbSession,
    _current_user: CurrentUser,
    payload: Annotated[list[PatternCreateRequest], Body(...)],
) -> PatternListResponse:
    patterns = await PatternKBService(session).bulk_create(payload)
    await session.commit()
    return PatternListResponse(
        items=[to_pattern_response(pattern) for pattern in patterns],
        total=len(patterns),
    )


@router.get("", response_model=PatternListResponse)
async def list_patterns(session: DbSession, _current_user: CurrentUser) -> PatternListResponse:
    patterns = await PatternRepository(session).list_active()
    return PatternListResponse(
        items=[to_pattern_response(pattern) for pattern in patterns],
        total=len(patterns),
    )


@router.post("/search", response_model=PatternSearchResponse)
async def search_patterns(
    payload: PatternSearchRequest,
    session: DbSession,
    _current_user: CurrentUser,
) -> PatternSearchResponse:
    results = await PatternKBService(session).search(
        query=payload.query,
        tags=payload.tags,
        top_k=payload.top_k,
    )
    return PatternSearchResponse(results=results)


@router.get("/{pattern_id}", response_model=PatternResponse)
async def get_pattern(
    pattern_id: str,
    session: DbSession,
    _current_user: CurrentUser,
) -> PatternResponse:
    pattern = await PatternRepository(session).get_active(pattern_id)
    if pattern is None:
        raise APIError(code="pattern_not_found", message="Pattern not found", status_code=404)
    return to_pattern_response(pattern)


@router.patch("/{pattern_id}", response_model=PatternResponse)
async def update_pattern(
    pattern_id: str,
    payload: PatternUpdateRequest,
    session: DbSession,
    _current_user: CurrentUser,
) -> PatternResponse:
    repo = PatternRepository(session)
    pattern = await repo.get_active(pattern_id)
    if pattern is None:
        raise APIError(code="pattern_not_found", message="Pattern not found", status_code=404)
    updated = await PatternKBService(session).update(pattern, payload)
    await session.commit()
    return to_pattern_response(updated)


@router.delete("/{pattern_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_pattern(
    pattern_id: str,
    session: DbSession,
    _current_user: CurrentUser,
) -> Response:
    repo = PatternRepository(session)
    pattern = await repo.get_active(pattern_id)
    if pattern is None:
        raise APIError(code="pattern_not_found", message="Pattern not found", status_code=404)
    await repo.soft_delete(pattern)
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
