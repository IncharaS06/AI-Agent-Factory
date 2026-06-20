from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import CurrentUser, DbSession
from app.api.projects import get_owned_project_or_404
from app.core.errors import APIError
from app.db.enums import RunStatus
from app.db.models import Run
from app.db.repositories.runs import RunRepository
from app.schemas.runs import RunListResponse, RunResponse
from app.services.run_manager import RunManager

router = APIRouter(prefix="/projects/{project_id}/runs", tags=["runs"])


def to_run_response(run: Run) -> RunResponse:
    return RunResponse(
        id=run.id,
        project_id=run.project_id,
        workflow_name=run.workflow_name,
        status=run.status,
        current_node=run.current_node,
        checkpoint_thread_id=run.checkpoint_thread_id,
        input_json=run.input_json,
        output_json=run.output_json,
        token_total=run.token_total,
        cost_total_usd=run.cost_total_usd,
        last_error=run.last_error,
    )


async def get_run_or_404(
    *,
    project_id: str,
    run_id: str,
    session: DbSession,
    current_user: CurrentUser,
) -> Run:
    await get_owned_project_or_404(
        session=session,
        current_user=current_user,
        project_id=project_id,
    )
    run = await RunRepository(session).get_by_project(project_id=project_id, run_id=run_id)
    if run is None:
        raise APIError(code="run_not_found", message="Run not found", status_code=404)
    return run


@router.get("", response_model=RunListResponse)
async def list_runs(
    project_id: str,
    session: DbSession,
    current_user: CurrentUser,
    status: Annotated[RunStatus | None, Query()] = None,
) -> RunListResponse:
    await get_owned_project_or_404(
        session=session,
        current_user=current_user,
        project_id=project_id,
    )
    runs = await RunRepository(session).list_by_project(project_id=project_id, status=status)
    return RunListResponse(items=[to_run_response(run) for run in runs], total=len(runs))


@router.get("/{run_id}", response_model=RunResponse)
async def get_run(
    project_id: str,
    run_id: str,
    session: DbSession,
    current_user: CurrentUser,
) -> RunResponse:
    run = await get_run_or_404(
        project_id=project_id,
        run_id=run_id,
        session=session,
        current_user=current_user,
    )
    return to_run_response(run)


@router.post("/{run_id}/resume", response_model=RunResponse)
async def resume_run(
    project_id: str,
    run_id: str,
    session: DbSession,
    current_user: CurrentUser,
) -> RunResponse:
    run = await get_run_or_404(
        project_id=project_id,
        run_id=run_id,
        session=session,
        current_user=current_user,
    )
    resumed = await RunManager(session).resume_run(run)
    return to_run_response(resumed)
