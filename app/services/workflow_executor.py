import logging

from app.db.enums import WorkflowName
from app.db.session import get_sessionmaker
from app.workflows.codegen.runner import run_codegen_workflow
from app.workflows.planning.runner import run_planning_workflow
from app.workflows.requirements.runner import run_requirements_workflow

logger = logging.getLogger(__name__)


async def execute_workflow_background(
    *,
    project_id: str,
    run_id: str,
    workflow_name: WorkflowName,
) -> None:
    async_session = get_sessionmaker()
    async with async_session() as session:
        if workflow_name == WorkflowName.REQUIREMENTS:
            await run_requirements_workflow(project_id=project_id, run_id=run_id, session=session)
            return
        if workflow_name == WorkflowName.PLANNING:
            await run_planning_workflow(project_id=project_id, run_id=run_id, session=session)
            return
        if workflow_name == WorkflowName.CODEGEN:
            await run_codegen_workflow(project_id=project_id, run_id=run_id, session=session)
            return
        logger.info(
            "workflow_execution_not_implemented",
            extra={
                "project_id": project_id,
                "run_id": run_id,
                "workflow_name": workflow_name.value,
            },
        )
