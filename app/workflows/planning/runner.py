from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import RunStatus
from app.db.repositories.runs import RunRepository
from app.services.sse_bus import emit_run_event
from app.workflows.common.hooks import with_node_hooks
from app.workflows.common.node_context import NodeContext
from app.workflows.planning.nodes import (
    architect_node,
    critic_node,
    load_requirements_node,
    persist_plan_node,
    planner_node,
    request_planning_approval_node,
    research_node,
    route_complexity_node,
    select_patterns_node,
)
from app.workflows.planning.state import PlanningState


async def run_planning_workflow(
    *,
    project_id: str,
    run_id: str,
    session: AsyncSession,
) -> None:
    run = await RunRepository(session).get_by_project(project_id=project_id, run_id=run_id)
    if run is None:
        return
    run.status = RunStatus.RUNNING
    run.current_node = "load_requirements"
    await emit_run_event(
        session=session,
        project_id=project_id,
        run_id=run_id,
        event_type="run_started",
        payload={"workflow_name": "planning"},
    )
    await session.commit()

    state: PlanningState = {"project_id": project_id, "run_id": run_id, "critic_iteration": 0}

    try:
        for node_name, node_fn in [
            ("load_requirements", _load_requirements),
            ("complexity_router", _route_complexity),
            ("pattern_selector", _select_patterns),
            ("researcher_subgraph", _research),
            ("architect", _architect),
            ("planner", _planner),
            ("critic", _critic),
            ("persist_plan", _persist_plan),
            ("approval_interrupt", _approval),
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
        raise


async def _load_requirements(state: dict, context: NodeContext) -> dict:
    return await load_requirements_node(state, context.session)


async def _route_complexity(state: dict, _context: NodeContext) -> dict:
    return route_complexity_node(state)


async def _select_patterns(state: dict, context: NodeContext) -> dict:
    return await select_patterns_node(state, context.session)


async def _research(state: dict, context: NodeContext) -> dict:
    return await research_node(state, context.session)


async def _architect(state: dict, _context: NodeContext) -> dict:
    return architect_node(state)


async def _planner(state: dict, _context: NodeContext) -> dict:
    return planner_node(state)


async def _critic(state: dict, _context: NodeContext) -> dict:
    return critic_node(state)


async def _persist_plan(state: dict, context: NodeContext) -> dict:
    return await persist_plan_node(state, context.session)


async def _approval(state: dict, context: NodeContext) -> dict:
    return await request_planning_approval_node(state, context.session)
