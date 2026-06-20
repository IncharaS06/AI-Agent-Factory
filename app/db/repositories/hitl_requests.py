from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import HITLRequestStatus, HITLRequestType
from app.db.models import HITLRequest
from app.db.repositories.base import BaseRepository


class HITLRequestRepository(BaseRepository[HITLRequest]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session=session, model=HITLRequest)

    async def create_request(
        self,
        *,
        project_id: str,
        run_id: str,
        request_id: str,
        request_type: HITLRequestType,
        payload: dict,
        checkpoint_id: str | None = None,
    ) -> HITLRequest:
        request = HITLRequest(
            project_id=project_id,
            run_id=run_id,
            request_id=request_id,
            type=request_type,
            status=HITLRequestStatus.PENDING,
            payload_json=payload,
            checkpoint_id=checkpoint_id,
        )
        self.session.add(request)
        await self.session.flush()
        return request

    async def get_by_request_id(
        self,
        *,
        project_id: str,
        run_id: str,
        request_id: str,
    ) -> HITLRequest | None:
        result = await self.session.execute(
            select(HITLRequest).where(
                HITLRequest.project_id == project_id,
                HITLRequest.run_id == run_id,
                HITLRequest.request_id == request_id,
            ),
        )
        return result.scalar_one_or_none()

    async def get_pending_for_run(self, *, project_id: str, run_id: str) -> HITLRequest | None:
        result = await self.session.execute(
            select(HITLRequest)
            .where(
                HITLRequest.project_id == project_id,
                HITLRequest.run_id == run_id,
                HITLRequest.status == HITLRequestStatus.PENDING,
            )
            .order_by(HITLRequest.created_at.desc()),
        )
        return result.scalars().first()

    async def answer(self, request: HITLRequest, response: dict) -> HITLRequest:
        request.status = HITLRequestStatus.ANSWERED
        request.response_json = response
        request.answered_at = datetime.now(UTC)
        await self.session.flush()
        return request
