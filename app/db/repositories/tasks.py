from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Task
from app.db.repositories.base import BaseRepository


class TaskRepository(BaseRepository[Task]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session=session, model=Task)

    async def list_by_run(self, *, project_id: str, run_id: str) -> list[Task]:
        result = await self.session.execute(
            select(Task)
            .where(Task.project_id == project_id, Task.run_id == run_id)
            .order_by(Task.ordinal.asc()),
        )
        return list(result.scalars().all())

    async def get_by_project_run(
        self,
        *,
        project_id: str,
        run_id: str,
        task_id: str,
    ) -> Task | None:
        result = await self.session.execute(
            select(Task).where(
                Task.project_id == project_id,
                Task.run_id == run_id,
                Task.id == task_id,
            ),
        )
        return result.scalar_one_or_none()

    async def replace_tasks(self, *, project_id: str, run_id: str, tasks: list[Task]) -> None:
        await self.session.execute(
            delete(Task).where(Task.project_id == project_id, Task.run_id == run_id),
        )
        self.session.add_all(tasks)
        await self.session.flush()
