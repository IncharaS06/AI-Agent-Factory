from fastapi import APIRouter
from fastapi.responses import FileResponse

from app.core.errors import APIError
from app.workflows.common.graph_visualization import VALID_WORKFLOW_NAMES, render_graph_png

router = APIRouter(prefix="/workflows", tags=["workflow-graphs"])


@router.get("/{workflow_name}/graph.png")
async def get_workflow_graph_png(workflow_name: str) -> FileResponse:
    if workflow_name not in VALID_WORKFLOW_NAMES:
        raise APIError(code="workflow_not_found", message="Workflow not found", status_code=404)
    path = render_graph_png(workflow_name)
    return FileResponse(path, media_type="image/png", filename=f"{workflow_name}_graph.png")
