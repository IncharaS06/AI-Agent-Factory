from collections.abc import Callable
from typing import Any


def safe_tool_result(tool_name: str, fn: Callable[..., Any], *args, **kwargs) -> dict[str, Any]:
    """Return tool errors as model-consumable payloads instead of raising."""
    try:
        return {"ok": True, "tool": tool_name, "result": fn(*args, **kwargs)}
    except Exception as exc:  # noqa: BLE001 - tool errors should be returned to model
        return {
            "ok": False,
            "tool": tool_name,
            "error": {
                "code": exc.__class__.__name__,
                "message": str(exc),
            },
        }


def create_tool_node(tools: list[Any]) -> Any:
    """Create LangGraph ToolNode lazily.

    Workflow milestones will use this helper for actual tool-calling nodes.
    """
    try:
        from langgraph.prebuilt import ToolNode
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError("LangGraph ToolNode is unavailable. Install langgraph.") from exc
    return ToolNode(tools)
