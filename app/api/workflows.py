from fastapi import APIRouter, BackgroundTasks, Header, Response, status

from app.api.deps import CurrentUser, DbSession
from app.api.projects import get_owned_project_or_404
from app.db.enums import RunStatus, WorkflowName
from app.schemas.runs import WorkflowTriggerRequest, WorkflowTriggerResponse
from app.services.run_manager import RunManager, run_to_urls
from app.services.workflow_executor import execute_workflow_background

router = APIRouter(prefix="/projects/{project_id}/workflows", tags=["workflows"])


async def _trigger_workflow(
    *,
    project_id: str,
    workflow_name: WorkflowName,
    payload: WorkflowTriggerRequest,
    response: Response,
    session: DbSession,
    current_user: CurrentUser,
    idempotency_key: str | None,
    background_tasks: BackgroundTasks | None = None,
    execute_background: bool = False,
) -> WorkflowTriggerResponse:
    await get_owned_project_or_404(
        session=session,
        current_user=current_user,
        project_id=project_id,
    )
    run = await RunManager(session).create_run(
        project_id=project_id,
        workflow_name=workflow_name,
        input_json=payload.input,
        idempotency_key=idempotency_key,
    )
    if execute_background and background_tasks is not None and run.status == RunStatus.QUEUED:
        background_tasks.add_task(
            execute_workflow_background,
            project_id=project_id,
            run_id=run.id,
            workflow_name=workflow_name,
        )
    urls = run_to_urls(project_id, run.id, workflow_name)
    response.status_code = status.HTTP_202_ACCEPTED
    response.headers["Location"] = urls["run_url"]
    return WorkflowTriggerResponse(
        run_id=run.id,
        project_id=project_id,
        workflow_name=workflow_name,
        status=run.status,
        run_url=urls["run_url"],
        events_url=urls["events_url"],
        hitl_ws_url=urls["hitl_ws_url"],
    )


@router.post("/requirements", response_model=WorkflowTriggerResponse, status_code=202)
async def trigger_requirements_workflow(
    project_id: str,
    payload: WorkflowTriggerRequest,
    response: Response,
    background_tasks: BackgroundTasks,
    session: DbSession,
    current_user: CurrentUser,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> WorkflowTriggerResponse:
    return await _trigger_workflow(
        project_id=project_id,
        workflow_name=WorkflowName.REQUIREMENTS,
        payload=payload,
        response=response,
        session=session,
        current_user=current_user,
        idempotency_key=idempotency_key,
        background_tasks=background_tasks,
        execute_background=True,
    )


@router.post("/planning", response_model=WorkflowTriggerResponse, status_code=202)
async def trigger_planning_workflow(
    project_id: str,
    payload: WorkflowTriggerRequest,
    response: Response,
    background_tasks: BackgroundTasks,
    session: DbSession,
    current_user: CurrentUser,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> WorkflowTriggerResponse:
    return await _trigger_workflow(
        project_id=project_id,
        workflow_name=WorkflowName.PLANNING,
        payload=payload,
        response=response,
        session=session,
        current_user=current_user,
        idempotency_key=idempotency_key,
        background_tasks=background_tasks,
        execute_background=True,
    )


@router.post("/codegen", response_model=WorkflowTriggerResponse, status_code=202)
async def trigger_codegen_workflow(
    project_id: str,
    payload: WorkflowTriggerRequest,
    response: Response,
    background_tasks: BackgroundTasks,
    session: DbSession,
    current_user: CurrentUser,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> WorkflowTriggerResponse:
    return await _trigger_workflow(
        project_id=project_id,
        workflow_name=WorkflowName.CODEGEN,
        payload=payload,
        response=response,
        session=session,
        current_user=current_user,
        idempotency_key=idempotency_key,
        background_tasks=background_tasks,
        execute_background=True,
    )
