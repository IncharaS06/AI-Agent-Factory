from fastapi import APIRouter

from app.api import (
    approvals,
    artifacts,
    auth,
    documents,
    health,
    hitl_ws,
    patterns,
    projects,
    research,
    runs,
    sse,
    tasks,
    traceability,
    usage,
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
api_router.include_router(tasks.router)
api_router.include_router(research.router)
api_router.include_router(usage.router)
api_router.include_router(traceability.router)
api_router.include_router(approvals.router)
api_router.include_router(artifacts.router)
api_router.include_router(hitl_ws.router)
api_router.include_router(workflow_graphs.router)
