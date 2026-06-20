from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.api.projects import get_owned_project_or_404
from app.schemas.traceability import TraceabilityResponse
from app.services.traceability_service import TraceabilityService

router = APIRouter(prefix="/projects/{project_id}/traceability", tags=["traceability"])


@router.get("", response_model=TraceabilityResponse)
async def get_project_traceability(
    project_id: str,
    session: DbSession,
    current_user: CurrentUser,
) -> TraceabilityResponse:
    await get_owned_project_or_404(
        session=session,
        current_user=current_user,
        project_id=project_id,
    )
    return await TraceabilityService(session).build_project_traceability(project_id)
