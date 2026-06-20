from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import ProjectStatus
from app.db.models import Project
from app.db.repositories.base import BaseRepository


class ProjectRepository(BaseRepository[Project]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session=session, model=Project)

    async def create_project(
        self,
        *,
        owner_user_id: str,
        name: str,
        description: str | None,
    ) -> Project:
        project = Project(
            owner_user_id=owner_user_id,
            name=name,
            description=description,
            status=ProjectStatus.DRAFT,
        )
        self.session.add(project)
        await self.session.flush()
        return project

    async def list_by_owner(self, owner_user_id: str) -> list[Project]:
        result = await self.session.execute(
            self._owned_query(owner_user_id).order_by(Project.created_at.desc()),
        )
        return list(result.scalars().all())

    async def get_by_owner(self, *, project_id: str, owner_user_id: str) -> Project | None:
        result = await self.session.execute(
            self._owned_query(owner_user_id).where(Project.id == project_id),
        )
        return result.scalar_one_or_none()

    async def update_project(
        self,
        project: Project,
        *,
        name: str | None = None,
        description: str | None = None,
        status: ProjectStatus | None = None,
    ) -> Project:
        if name is not None:
            project.name = name
        if description is not None:
            project.description = description
        if status is not None:
            project.status = status
        await self.session.flush()
        return project

    @staticmethod
    def _owned_query(owner_user_id: str) -> Select[tuple[Project]]:
        return select(Project).where(Project.owner_user_id == owner_user_id)
