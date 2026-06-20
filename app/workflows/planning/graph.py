from typing import Any

from app.workflows.planning.nodes import critic_passed
from app.workflows.planning.state import PlanningState


def build_planning_graph() -> Any:
    """Build the Planning StateGraph shape.

    This graph makes router, planner/critic loop, and approval path explicit.
    The DB-aware runner executes equivalent deterministic nodes for local tests.
    """
    try:
        from langgraph.graph import END, START, StateGraph
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError("LangGraph is unavailable. Install langgraph.") from exc

    async def passthrough(state: PlanningState) -> PlanningState:
        return state

    graph = StateGraph(PlanningState)
    graph.add_node("load_requirements", passthrough)
    graph.add_node("complexity_router", passthrough)
    graph.add_node("pattern_selector", passthrough)
    graph.add_node("researcher_subgraph", passthrough)
    graph.add_node("architect", passthrough)
    graph.add_node("planner", passthrough)
    graph.add_node("critic", passthrough)
    graph.add_node("persist_plan", passthrough)
    graph.add_node("approval_interrupt", passthrough)

    graph.add_edge(START, "load_requirements")
    graph.add_edge("load_requirements", "complexity_router")
    graph.add_edge("complexity_router", "pattern_selector")
    graph.add_edge("pattern_selector", "researcher_subgraph")
    graph.add_edge("researcher_subgraph", "architect")
    graph.add_edge("architect", "planner")
    graph.add_edge("planner", "critic")
    graph.add_conditional_edges(
        "critic",
        critic_passed,
        {"persist": "persist_plan", "revise": "planner"},
    )
    graph.add_edge("persist_plan", "approval_interrupt")
    graph.add_edge("approval_interrupt", END)
    return graph
