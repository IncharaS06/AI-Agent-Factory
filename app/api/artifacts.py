from fastapi import APIRouter
from fastapi.responses import FileResponse

from app.api.deps import CurrentUser, DbSession
from app.api.runs import get_run_or_404
from app.core.errors import APIError
from app.db.repositories.artifacts import ArtifactRepository
from app.services.filestore import FileStore

router = APIRouter(prefix="/projects/{project_id}/runs/{run_id}/artifacts", tags=["artifacts"])


@router.get("")
async def download_run_artifact(
    project_id: str,
    run_id: str,
    session: DbSession,
    current_user: CurrentUser,
) -> FileResponse:
    await get_run_or_404(
        project_id=project_id,
        run_id=run_id,
        session=session,
        current_user=current_user,
    )
    artifact = await ArtifactRepository(session).get_latest_by_type(
        project_id=project_id,
        run_id=run_id,
        artifact_type="bundle",
    )
    if artifact is None:
        raise APIError(code="artifact_not_found", message="Artifact not found", status_code=404)
    path = FileStore().project_path(project_id, artifact.storage_path)
    if not path.exists():
        raise APIError(
            code="artifact_not_found",
            message="Artifact file not found",
            status_code=404,
        )
    return FileResponse(path, media_type=artifact.mime_type, filename="bundle.zip")
