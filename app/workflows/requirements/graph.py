from typing import Any

from app.workflows.requirements.nodes import needs_clarification
from app.workflows.requirements.state import RequirementsState


def build_requirements_graph() -> Any:
    """Build the Requirements Gathering StateGraph.

    The production runner currently executes the same node sequence with DB-aware
    wrappers. This graph function makes the required LangGraph shape explicit:
    state schema, nodes, edges, and conditional edge for the reflection gap loop.
    """
    try:
        from langgraph.graph import END, START, StateGraph
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError("LangGraph is unavailable. Install langgraph.") from exc

    async def load_documents(state: RequirementsState) -> RequirementsState:
        return state

    async def extract_requirements(state: RequirementsState) -> RequirementsState:
        return state

    async def self_critique(state: RequirementsState) -> RequirementsState:
        return state

    async def clarification_interrupt(state: RequirementsState) -> RequirementsState:
        return state

    async def render_artifacts(state: RequirementsState) -> RequirementsState:
        return state

    async def approval_interrupt(state: RequirementsState) -> RequirementsState:
        return state

    graph = StateGraph(RequirementsState)
    graph.add_node("load_documents", load_documents)
    graph.add_node("extract_requirements", extract_requirements)
    graph.add_node("self_critique_gap_analysis", self_critique)
    graph.add_node("clarification_interrupt", clarification_interrupt)
    graph.add_node("render_requirements_artifacts", render_artifacts)
    graph.add_node("approval_interrupt", approval_interrupt)

    graph.add_edge(START, "load_documents")
    graph.add_edge("load_documents", "extract_requirements")
    graph.add_edge("extract_requirements", "self_critique_gap_analysis")
    graph.add_conditional_edges(
        "self_critique_gap_analysis",
        needs_clarification,
        {"clarify": "clarification_interrupt", "render": "render_requirements_artifacts"},
    )
    graph.add_edge("clarification_interrupt", END)
    graph.add_edge("render_requirements_artifacts", "approval_interrupt")
    graph.add_edge("approval_interrupt", END)
    return graph
