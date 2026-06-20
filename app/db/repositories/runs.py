from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import RunStatus, WorkflowName
from app.db.models import Run
from app.db.repositories.base import BaseRepository

ACTIVE_RUN_STATUSES = {
    RunStatus.QUEUED,
    RunStatus.RUNNING,
    RunStatus.PAUSED,
    RunStatus.AWAITING_APPROVAL,
}


class RunRepository(BaseRepository[Run]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session=session, model=Run)

    async def create_run(
        self,
        *,
        project_id: str,
        workflow_name: WorkflowName,
        input_json: dict,
        idempotency_key: str | None,
    ) -> Run:
        run = Run(
            project_id=project_id,
            workflow_name=workflow_name,
            status=RunStatus.QUEUED,
            checkpoint_thread_id=None,
            idempotency_key=idempotency_key,
            input_json=input_json,
            output_json={},
        )
        run.checkpoint_thread_id = f"{project_id}:{run.id}"
        self.session.add(run)
        await self.session.flush()
        return run

    async def get_by_project(self, *, project_id: str, run_id: str) -> Run | None:
        result = await self.session.execute(
            select(Run).where(Run.project_id == project_id, Run.id == run_id),
        )
        return result.scalar_one_or_none()

    async def list_by_project(
        self,
        *,
        project_id: str,
        status: RunStatus | None = None,
    ) -> list[Run]:
        query = self._project_query(project_id)
        if status is not None:
            query = query.where(Run.status == status)
        result = await self.session.execute(query.order_by(Run.created_at.desc()))
        return list(result.scalars().all())

    async def get_active_for_project(self, project_id: str) -> Run | None:
        result = await self.session.execute(
            self._project_query(project_id)
            .where(Run.status.in_(ACTIVE_RUN_STATUSES))
            .order_by(Run.created_at.desc()),
        )
        return result.scalars().first()

    async def get_by_idempotency_key(
        self,
        *,
        project_id: str,
        idempotency_key: str,
    ) -> Run | None:
        result = await self.session.execute(
            self._project_query(project_id).where(Run.idempotency_key == idempotency_key),
        )
        return result.scalar_one_or_none()

    @staticmethod
    def _project_query(project_id: str) -> Select[tuple[Run]]:
        return select(Run).where(Run.project_id == project_id)
