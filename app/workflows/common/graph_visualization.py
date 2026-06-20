from pathlib import Path

from app.core.config import Settings, get_settings

PLACEHOLDER_PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
    "0000000a49444154789c6360000002000100ffff03000006000557bfab00000000"
    "49454e44ae426082"
)

VALID_WORKFLOW_NAMES = {"requirements", "planning", "codegen"}


def graph_cache_dir(settings: Settings | None = None) -> Path:
    _ = settings or get_settings()
    directory = Path("generated/graph_png_cache")
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def cached_graph_png_path(workflow_name: str, settings: Settings | None = None) -> Path:
    if workflow_name not in VALID_WORKFLOW_NAMES:
        raise ValueError(f"Unknown workflow graph: {workflow_name}")
    return graph_cache_dir(settings) / f"{workflow_name}_graph.png"


def render_graph_png(workflow_name: str, compiled_graph=None) -> Path:
    """Render and cache graph PNG.

    If a compiled LangGraph graph is not supplied yet, a tiny placeholder PNG is
    returned. Real workflow milestones will pass compiled graphs with
    `get_graph().draw_mermaid_png()`.
    """
    path = cached_graph_png_path(workflow_name)
    if compiled_graph is not None:
        png_bytes = compiled_graph.get_graph().draw_mermaid_png()
    else:
        png_bytes = PLACEHOLDER_PNG
    path.write_bytes(png_bytes)
    return path
