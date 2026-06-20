from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.db.session import ping_database
from app.schemas.common import HealthResponse
from app.services.chroma_client import ping_chroma

router = APIRouter(tags=["health"])


@router.get("/healthz", response_model=HealthResponse)
async def healthz(settings: Annotated[Settings, Depends(get_settings)]) -> HealthResponse:
    database_ok = await ping_database(settings)
    data_root_ok = settings.data_root_path.exists() or settings.data_root_path.parent.exists()
    chroma_ok = ping_chroma(settings)
    return HealthResponse(
        status="ok" if database_ok and data_root_ok and chroma_ok else "degraded",
        app_name=settings.app_name,
        app_version=settings.app_version,
        environment=settings.app_env,
        checks={
            "sqlite": "ok" if database_ok else "error",
            "filesystem": "ok" if data_root_ok else "error",
            "chroma": "ok" if chroma_ok else "error",
        },
    )
