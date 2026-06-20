from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import RunEvent
from app.db.repositories.base import BaseRepository


class RunEventRepository(BaseRepository[RunEvent]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session=session, model=RunEvent)

    async def create_event(
        self,
        *,
        project_id: str,
        run_id: str,
        event_type: str,
        payload: dict,
    ) -> RunEvent:
        event = RunEvent(
            project_id=project_id,
            run_id=run_id,
            event_type=event_type,
            payload_json=payload,
        )
        self.session.add(event)
        await self.session.flush()
        return event

    async def list_by_run(
        self,
        *,
        project_id: str,
        run_id: str,
        after_event_id: str | None = None,
    ) -> list[RunEvent]:
        query = select(RunEvent).where(
            RunEvent.project_id == project_id,
            RunEvent.run_id == run_id,
        )
        if after_event_id:
            marker = await self.session.get(RunEvent, after_event_id)
            if marker is not None:
                query = query.where(RunEvent.created_at > marker.created_at)
        result = await self.session.execute(query.order_by(RunEvent.created_at.asc()))
        return list(result.scalars().all())
