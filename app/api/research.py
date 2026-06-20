from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.api.runs import get_run_or_404
from app.db.models import ResearchLog
from app.db.repositories.research_logs import ResearchLogRepository
from app.schemas.research import ResearchLogListResponse, ResearchLogResponse

router = APIRouter(prefix="/projects/{project_id}/runs/{run_id}/research", tags=["research"])


def to_research_response(log: ResearchLog) -> ResearchLogResponse:
    return ResearchLogResponse(
        id=log.id,
        project_id=log.project_id,
        run_id=log.run_id,
        source_kind=log.source_kind,
        source_id=log.source_id,
        citation=log.citation,
        claim=log.claim,
        confidence=log.confidence,
    )


@router.get("", response_model=ResearchLogListResponse)
async def list_research_logs(
    project_id: str,
    run_id: str,
    session: DbSession,
    current_user: CurrentUser,
) -> ResearchLogListResponse:
    await get_run_or_404(
        project_id=project_id,
        run_id=run_id,
        session=session,
        current_user=current_user,
    )
    logs = await ResearchLogRepository(session).list_by_run(project_id=project_id, run_id=run_id)
    return ResearchLogListResponse(
        items=[to_research_response(log) for log in logs],
        total=len(logs),
    )
