from typing import Any

from app.workflows.codegen.state import CodegenState


def build_codegen_graph() -> Any:
    """Build Code Generation StateGraph shape.

    This exposes the top-level plan-and-execute consumer and final approval path.
    Dynamic per-task subgraph construction is represented by the execute_tasks node
    in the deterministic runner and can be expanded behind this boundary.
    """
    try:
        from langgraph.graph import END, START, StateGraph
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError("LangGraph is unavailable. Install langgraph.") from exc

    async def passthrough(state: CodegenState) -> CodegenState:
        return state

    graph = StateGraph(CodegenState)
    graph.add_node("load_approved_plan", passthrough)
    graph.add_node("dynamic_task_subgraph", passthrough)
    graph.add_node("bundle_workspace", passthrough)
    graph.add_node("final_approval_interrupt", passthrough)
    graph.add_edge(START, "load_approved_plan")
    graph.add_edge("load_approved_plan", "dynamic_task_subgraph")
    graph.add_edge("dynamic_task_subgraph", "bundle_workspace")
    graph.add_edge("bundle_workspace", "final_approval_interrupt")
    graph.add_edge("final_approval_interrupt", END)
    return graph
