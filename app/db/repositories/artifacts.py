from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Artifact
from app.db.repositories.base import BaseRepository


class ArtifactRepository(BaseRepository[Artifact]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session=session, model=Artifact)

    async def create_artifact(
        self,
        *,
        project_id: str,
        run_id: str,
        artifact_type: str,
        storage_path: str,
        mime_type: str,
        size_bytes: int | None = None,
    ) -> Artifact:
        artifact = Artifact(
            project_id=project_id,
            run_id=run_id,
            artifact_type=artifact_type,
            storage_path=storage_path,
            mime_type=mime_type,
            size_bytes=size_bytes,
        )
        self.session.add(artifact)
        await self.session.flush()
        return artifact

    async def get_latest_by_type(
        self,
        *,
        project_id: str,
        run_id: str,
        artifact_type: str,
    ) -> Artifact | None:
        result = await self.session.execute(
            select(Artifact)
            .where(
                Artifact.project_id == project_id,
                Artifact.run_id == run_id,
                Artifact.artifact_type == artifact_type,
            )
            .order_by(Artifact.created_at.desc()),
        )
        return result.scalars().first()
