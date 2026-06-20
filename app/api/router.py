from fastapi import APIRouter

from app.api import (
    approvals,
    auth,
    documents,
    health,
    hitl_ws,
    patterns,
    projects,
    runs,
    sse,
    workflow_graphs,
    workflows,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(projects.router)
api_router.include_router(documents.router)
api_router.include_router(patterns.router)
api_router.include_router(workflows.router)
api_router.include_router(runs.router)
api_router.include_router(sse.router)
api_router.include_router(approvals.router)
api_router.include_router(hitl_ws.router)
api_router.include_router(workflow_graphs.router)
