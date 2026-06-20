from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.api.runs import get_run_or_404
from app.core.errors import APIError
from app.db.models import Task
from app.db.repositories.tasks import TaskRepository
from app.schemas.tasks import TaskListResponse, TaskResponse, TaskUpdateRequest

router = APIRouter(prefix="/projects/{project_id}/runs/{run_id}/tasks", tags=["tasks"])


def to_task_response(task: Task) -> TaskResponse:
    return TaskResponse(
        id=task.id,
        project_id=task.project_id,
        run_id=task.run_id,
        ordinal=task.ordinal,
        title=task.title,
        description=task.description,
        target_files=task.target_files_json,
        acceptance_criteria=task.acceptance_criteria_json,
        dependencies=task.dependencies_json,
        pattern_refs=task.pattern_refs_json,
        requirement_refs=task.requirement_refs_json,
        status=task.status,
        generated_files=task.generated_files_json,
    )


@router.get("", response_model=TaskListResponse)
async def list_tasks(
    project_id: str,
    run_id: str,
    session: DbSession,
    current_user: CurrentUser,
) -> TaskListResponse:
    await get_run_or_404(
        project_id=project_id,
        run_id=run_id,
        session=session,
        current_user=current_user,
    )
    tasks = await TaskRepository(session).list_by_run(project_id=project_id, run_id=run_id)
    return TaskListResponse(items=[to_task_response(task) for task in tasks], total=len(tasks))


@router.patch("/{task_id}", response_model=TaskResponse)
async def update_task(
    project_id: str,
    run_id: str,
    task_id: str,
    payload: TaskUpdateRequest,
    session: DbSession,
    current_user: CurrentUser,
) -> TaskResponse:
    await get_run_or_404(
        project_id=project_id,
        run_id=run_id,
        session=session,
        current_user=current_user,
    )
    repo = TaskRepository(session)
    task = await repo.get_by_project_run(project_id=project_id, run_id=run_id, task_id=task_id)
    if task is None:
        raise APIError(code="task_not_found", message="Task not found", status_code=404)

    if payload.ordinal is not None:
        task.ordinal = payload.ordinal
    if payload.title is not None:
        task.title = payload.title
    if payload.description is not None:
        task.description = payload.description
    if payload.target_files is not None:
        task.target_files_json = payload.target_files
    if payload.acceptance_criteria is not None:
        task.acceptance_criteria_json = payload.acceptance_criteria
    if payload.dependencies is not None:
        task.dependencies_json = payload.dependencies
    if payload.pattern_refs is not None:
        task.pattern_refs_json = payload.pattern_refs
    if payload.requirement_refs is not None:
        task.requirement_refs_json = payload.requirement_refs
    if payload.status is not None:
        task.status = payload.status

    await _validate_task_dependencies(project_id=project_id, run_id=run_id, session=session)
    await session.commit()
    return to_task_response(task)


async def _validate_task_dependencies(*, project_id: str, run_id: str, session: DbSession) -> None:
    tasks = await TaskRepository(session).list_by_run(project_id=project_id, run_id=run_id)
    ordered_ids = [task.id for task in sorted(tasks, key=lambda item: item.ordinal)]
    position = {task_id: index for index, task_id in enumerate(ordered_ids)}
    for task in tasks:
        for dependency in task.dependencies_json:
            if dependency not in position or position[dependency] >= position[task.id]:
                raise APIError(
                    code="invalid_task_dependencies",
                    message="Task dependencies must refer only to earlier tasks",
                    status_code=422,
                    details={"task_id": task.id, "dependency": dependency},
                )
