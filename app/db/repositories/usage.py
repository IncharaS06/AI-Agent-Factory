from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import UsageRecord
from app.db.repositories.base import BaseRepository


class UsageRepository(BaseRepository[UsageRecord]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session=session, model=UsageRecord)

    async def create_usage(
        self,
        *,
        project_id: str,
        run_id: str,
        node: str,
        tool: str | None = None,
        model: str | None = None,
        tokens_in: int = 0,
        tokens_out: int = 0,
        cost_usd: float = 0.0,
        latency_ms: float | None = None,
    ) -> UsageRecord:
        record = UsageRecord(
            project_id=project_id,
            run_id=run_id,
            node=node,
            tool=tool,
            model=model,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            total_tokens=tokens_in + tokens_out,
            cost_usd=cost_usd,
            latency_ms=latency_ms,
        )
        self.session.add(record)
        await self.session.flush()
        return record

    async def list_by_run(self, *, project_id: str, run_id: str) -> list[UsageRecord]:
        result = await self.session.execute(
            select(UsageRecord)
            .where(UsageRecord.project_id == project_id, UsageRecord.run_id == run_id)
            .order_by(UsageRecord.created_at.asc()),
        )
        return list(result.scalars().all())
