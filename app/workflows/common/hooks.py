import logging
import time
from collections.abc import Awaitable, Callable
from typing import Any

from app.services.sse_bus import emit_run_event
from app.services.usage_tracer import usage_tracer
from app.workflows.common.node_context import NodeContext

logger = logging.getLogger(__name__)

NodeCallable = Callable[[dict[str, Any], NodeContext], Awaitable[dict[str, Any]]]


def with_node_hooks(node_name: str, fn: NodeCallable) -> NodeCallable:
    """Wrap a LangGraph node with the single observability seam.

    Responsibilities:
    - emit SSE node_started/node_completed/error events
    - start/flush usage tracing
    - structured node latency logging
    """

    async def wrapped(state: dict[str, Any], context: NodeContext) -> dict[str, Any]:
        started = time.perf_counter()
        usage_tracer.start()
        if context.session is not None:
            await emit_run_event(
                session=context.session,
                project_id=context.project_id,
                run_id=context.run_id,
                event_type="node_started",
                payload={"node": node_name},
            )
        logger.info(
            "node_started",
            extra={"project_id": context.project_id, "run_id": context.run_id, "node": node_name},
        )
        try:
            result = await fn(state, context)
            latency_ms = round((time.perf_counter() - started) * 1000, 2)
            if context.session is not None:
                usage = await usage_tracer.flush_to_db(
                    session=context.session,
                    project_id=context.project_id,
                    run_id=context.run_id,
                    node=node_name,
                    latency_ms=latency_ms,
                )
                await emit_run_event(
                    session=context.session,
                    project_id=context.project_id,
                    run_id=context.run_id,
                    event_type="tokens_used",
                    payload={
                        "node": node_name,
                        "tokens_in": usage.tokens_in,
                        "tokens_out": usage.tokens_out,
                        "cost_usd": usage.cost_usd,
                    },
                )
                await emit_run_event(
                    session=context.session,
                    project_id=context.project_id,
                    run_id=context.run_id,
                    event_type="node_completed",
                    payload={"node": node_name, "latency_ms": latency_ms},
                )
            logger.info(
                "node_completed",
                extra={
                    "project_id": context.project_id,
                    "run_id": context.run_id,
                    "node": node_name,
                    "latency_ms": latency_ms,
                },
            )
            return result
        except Exception as exc:
            latency_ms = round((time.perf_counter() - started) * 1000, 2)
            if context.session is not None:
                await emit_run_event(
                    session=context.session,
                    project_id=context.project_id,
                    run_id=context.run_id,
                    event_type="error",
                    payload={"node": node_name, "error": str(exc), "latency_ms": latency_ms},
                )
            logger.exception(
                "node_failed",
                extra={
                    "project_id": context.project_id,
                    "run_id": context.run_id,
                    "node": node_name,
                    "latency_ms": latency_ms,
                },
            )
            raise

    return wrapped
