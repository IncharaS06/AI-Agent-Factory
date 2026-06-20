from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import RunStatus
from app.db.repositories.runs import RunRepository
from app.services.sse_bus import emit_run_event
from app.workflows.codegen.nodes import (
    bundle_node,
    execute_tasks_node,
    final_approval_node,
    load_approved_plan_node,
)
from app.workflows.codegen.state import CodegenState
from app.workflows.common.hooks import with_node_hooks
from app.workflows.common.node_context import NodeContext


async def run_codegen_workflow(
    *,
    project_id: str,
    run_id: str,
    session: AsyncSession,
) -> None:
    run = await RunRepository(session).get_by_project(project_id=project_id, run_id=run_id)
    if run is None:
        return
    run.status = RunStatus.RUNNING
    run.current_node = "load_approved_plan"
    await emit_run_event(
        session=session,
        project_id=project_id,
        run_id=run_id,
        event_type="run_started",
        payload={"workflow_name": "codegen"},
    )
    await session.commit()

    state: CodegenState = {"project_id": project_id, "run_id": run_id}
    try:
        for node_name, node_fn in [
            ("load_approved_plan", _load_plan),
            ("dynamic_task_subgraph", _execute_tasks),
            ("bundle_workspace", _bundle),
            ("final_approval_interrupt", _approval),
        ]:
            state.update(
                await with_node_hooks(node_name, node_fn)(
                    state,
                    NodeContext(project_id, run_id, node_name, session),
                ),
            )
            if state.get("errors"):
                raise RuntimeError("; ".join(state["errors"]))
        await session.commit()
    except Exception as exc:  # noqa: BLE001
        run.status = RunStatus.FAILED
        run.last_error = str(exc)
        await emit_run_event(
            session=session,
            project_id=project_id,
            run_id=run_id,
            event_type="error",
            payload={"error": str(exc)},
        )
        await session.commit()
        return


async def _load_plan(state: dict, context: NodeContext) -> dict:
    return await load_approved_plan_node(state, context.session)


async def _execute_tasks(state: dict, context: NodeContext) -> dict:
    return await execute_tasks_node(state, context.session)


async def _bundle(state: dict, context: NodeContext) -> dict:
    return await bundle_node(state, context.session)


async def _approval(state: dict, context: NodeContext) -> dict:
    return await final_approval_node(state, context.session)
