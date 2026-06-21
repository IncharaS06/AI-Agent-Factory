import pytest

from app.db.enums import WorkflowName
from app.db.repositories.run_events import RunEventRepository
from app.db.repositories.runs import RunRepository
from app.db.repositories.usage import UsageRepository
from app.db.session import get_sessionmaker
from app.services.token_estimator import estimate_tokens
from app.services.usage_tracer import usage_tracer
from app.workflows.common.graph_config import workflow_config, workflow_thread_id
from app.workflows.common.hooks import with_node_hooks
from app.workflows.common.node_context import NodeContext
from app.workflows.common.tool_nodes import safe_tool_result


@pytest.mark.asyncio
async def test_node_hook_emits_events_and_usage():
    async_session = get_sessionmaker()
    async with async_session() as session:
        run = await RunRepository(session).create_run(
            project_id="hook-project",
            workflow_name=WorkflowName.REQUIREMENTS,
            input_json={},
            idempotency_key=None,
        )
        await session.commit()

        async def node(state, _context):
            usage_tracer.record_llm_call(
                prompt="hello prompt",
                completion="hello completion",
                model="test-model",
            )
            return {**state, "done": True}

        wrapped = with_node_hooks("test_node", node)
        result = await wrapped(
            {"started": True},
            NodeContext(
                project_id="hook-project",
                run_id=run.id,
                node="test_node",
                session=session,
            ),
        )
        await session.commit()

        events = await RunEventRepository(session).list_by_run(
            project_id="hook-project",
            run_id=run.id,
        )
        usage = await UsageRepository(session).list_by_run(project_id="hook-project", run_id=run.id)

    assert result["done"] is True
    assert {event.event_type for event in events} >= {
        "node_started",
        "tokens_used",
        "node_completed",
    }
    assert len(usage) == 1
    assert usage[0].node == "test_node"
    assert usage[0].total_tokens > 0


def test_workflow_config_uses_project_run_thread_id():
    assert workflow_thread_id("project-1", "run-1") == "project-1:run-1"
    assert workflow_config("project-1", "run-1") == {
        "configurable": {"thread_id": "project-1:run-1"},
    }


def test_safe_tool_result_returns_errors_without_raising():
    def broken_tool():
        raise ValueError("broken")

    result = safe_tool_result("broken_tool", broken_tool)

    assert result["ok"] is False
    assert result["tool"] == "broken_tool"
    assert result["error"]["code"] == "ValueError"


def test_token_estimator_is_stable():
    assert estimate_tokens("") == 0
    assert estimate_tokens("abcd") == 1
    assert estimate_tokens("a" * 40) == 10


def test_workflow_graph_png_endpoint(client):
    response = client.get("/workflows/requirements/graph.png")

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert response.content.startswith(b"\x89PNG")
    assert len(response.content) > 1000


def test_unknown_workflow_graph_returns_404(client):
    response = client.get("/workflows/unknown/graph.png")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "workflow_not_found"
