from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import RunStatus
from app.db.repositories.runs import RunRepository
from app.services.sse_bus import emit_run_event
from app.workflows.common.hooks import with_node_hooks
from app.workflows.common.node_context import NodeContext
from app.workflows.requirements.nodes import (
    create_clarification_request_node,
    extract_requirements_node,
    load_document_sections_node,
    needs_clarification,
    render_requirements_artifacts_node,
    request_approval_node,
    self_critique_gap_analysis_node,
)
from app.workflows.requirements.state import RequirementsState


async def run_requirements_workflow(
    *,
    project_id: str,
    run_id: str,
    session: AsyncSession,
) -> None:
    run = await RunRepository(session).get_by_project(project_id=project_id, run_id=run_id)
    if run is None:
        return

    run.status = RunStatus.RUNNING
    run.current_node = "load_documents"
    await emit_run_event(
        session=session,
        project_id=project_id,
        run_id=run_id,
        event_type="run_started",
        payload={"workflow_name": "requirements"},
    )
    await session.commit()

    state: RequirementsState = {
        "project_id": project_id,
        "run_id": run_id,
        "document_ids": list(run.input_json.get("document_ids", [])),
        "clarification_round": 0,
        "approved": False,
    }

    try:
        state.update(
            await with_node_hooks("load_documents", _load_documents)(
                state,
                NodeContext(project_id, run_id, "load_documents", session),
            ),
        )
        state.update(
            await with_node_hooks("extract_requirements", _extract_requirements)(
                state,
                NodeContext(project_id, run_id, "extract_requirements", session),
            ),
        )
        state.update(
            await with_node_hooks("self_critique_gap_analysis", _self_critique)(
                state,
                NodeContext(project_id, run_id, "self_critique_gap_analysis", session),
            ),
        )

        if needs_clarification(state) == "clarify":
            await with_node_hooks("clarification_interrupt", _clarification)(
                state,
                NodeContext(project_id, run_id, "clarification_interrupt", session),
            )
            await session.commit()
            return

        state.update(
            await with_node_hooks("render_requirements_artifacts", _render)(
                state,
                NodeContext(project_id, run_id, "render_requirements_artifacts", session),
            ),
        )
        state.update(
            await with_node_hooks("approval_interrupt", _approval)(
                state,
                NodeContext(project_id, run_id, "approval_interrupt", session),
            ),
        )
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


async def _load_documents(state: dict, context: NodeContext) -> dict:
    return await load_document_sections_node(state, context.session)


async def _extract_requirements(state: dict, _context: NodeContext) -> dict:
    return await extract_requirements_node(state)


async def _self_critique(state: dict, _context: NodeContext) -> dict:
    return await self_critique_gap_analysis_node(state)


async def _clarification(state: dict, context: NodeContext) -> dict:
    return await create_clarification_request_node(state, context.session)


async def _render(state: dict, _context: NodeContext) -> dict:
    return await render_requirements_artifacts_node(state)


async def _approval(state: dict, context: NodeContext) -> dict:
    return await request_approval_node(state, context.session)
