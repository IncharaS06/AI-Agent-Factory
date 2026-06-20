from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import ResearchSourceKind
from app.db.models import ResearchLog
from app.db.repositories.base import BaseRepository


class ResearchLogRepository(BaseRepository[ResearchLog]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session=session, model=ResearchLog)

    async def create_research_log(
        self,
        *,
        project_id: str,
        run_id: str,
        source_kind: ResearchSourceKind,
        source_id: str,
        citation: str,
        claim: str,
        confidence: float | None = None,
    ) -> ResearchLog:
        log = ResearchLog(
            project_id=project_id,
            run_id=run_id,
            source_kind=source_kind,
            source_id=source_id,
            citation=citation,
            claim=claim,
            confidence=confidence,
        )
        self.session.add(log)
        await self.session.flush()
        return log

    async def list_by_run(self, *, project_id: str, run_id: str) -> list[ResearchLog]:
        result = await self.session.execute(
            select(ResearchLog)
            .where(ResearchLog.project_id == project_id, ResearchLog.run_id == run_id)
            .order_by(ResearchLog.created_at.asc()),
        )
        return list(result.scalars().all())
