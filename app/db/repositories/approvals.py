from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import ApprovalDecision
from app.db.models import Approval
from app.db.repositories.base import BaseRepository


class ApprovalRepository(BaseRepository[Approval]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session=session, model=Approval)

    async def create_approval(
        self,
        *,
        project_id: str,
        run_id: str,
        request_id: str,
        stage: str,
        decision: ApprovalDecision,
        actor_user_id: str,
        feedback: str | None = None,
    ) -> Approval:
        approval = Approval(
            project_id=project_id,
            run_id=run_id,
            request_id=request_id,
            stage=stage,
            decision=decision,
            feedback=feedback,
            actor_user_id=actor_user_id,
        )
        self.session.add(approval)
        await self.session.flush()
        return approval
