import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import APIError
from app.db.enums import ApprovalDecision, HITLRequestStatus, HITLRequestType, RunStatus
from app.db.models import HITLRequest, Run
from app.db.repositories.approvals import ApprovalRepository
from app.db.repositories.hitl_requests import HITLRequestRepository
from app.schemas.hitl import (
    ApprovalResponseRequest,
    ClarificationResponseRequest,
    HITLMessageEnvelope,
)
from app.services.sse_bus import emit_run_event


def hitl_request_to_envelope(request: HITLRequest) -> HITLMessageEnvelope:
    message_type = (
        "clarification_request"
        if request.type == HITLRequestType.CLARIFICATION
        else "approval_request"
    )
    return HITLMessageEnvelope(
        type=message_type,
        request_id=request.request_id,
        payload=request.payload_json,
    )


class HITLManager:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = HITLRequestRepository(session)

    async def create_approval_request(self, *, run: Run, payload: dict) -> HITLRequest:
        request = await self.repo.create_request(
            project_id=run.project_id,
            run_id=run.id,
            request_id=str(uuid.uuid4()),
            request_type=HITLRequestType.APPROVAL,
            payload=payload,
            checkpoint_id=run.checkpoint_thread_id,
        )
        run.status = RunStatus.AWAITING_APPROVAL
        await emit_run_event(
            session=self.session,
            project_id=run.project_id,
            run_id=run.id,
            event_type="approval_requested",
            payload={"request_id": request.request_id},
        )
        await self.session.commit()
        return request

    async def respond_to_clarification(
        self,
        *,
        run: Run,
        payload: ClarificationResponseRequest,
    ) -> HITLRequest:
        request = await self._pending_request_or_404(
            run=run,
            request_id=payload.request_id,
            request_type=HITLRequestType.CLARIFICATION,
        )
        await self.repo.answer(
            request,
            {"answers": [answer.model_dump() for answer in payload.answers]},
        )
        await emit_run_event(
            session=self.session,
            project_id=run.project_id,
            run_id=run.id,
            event_type="clarification_answered",
            payload={"request_id": request.request_id},
        )
        await self.session.commit()
        return request

    async def respond_to_approval(
        self,
        *,
        run: Run,
        actor_user_id: str,
        payload: ApprovalResponseRequest,
    ) -> HITLRequest | None:
        request = None
        if payload.request_id:
            request = await self._pending_request_or_404(
                run=run,
                request_id=payload.request_id,
                request_type=HITLRequestType.APPROVAL,
            )
            await self.repo.answer(request, payload.model_dump())

        decision = (
            ApprovalDecision.APPROVE
            if payload.decision == "approve"
            else ApprovalDecision.REJECT
        )
        await ApprovalRepository(self.session).create_approval(
            project_id=run.project_id,
            run_id=run.id,
            request_id=payload.request_id or "manual-rest-approval",
            stage=run.workflow_name.value,
            decision=decision,
            actor_user_id=actor_user_id,
            feedback=payload.feedback,
        )
        run.status = (
            RunStatus.COMPLETED
            if decision == ApprovalDecision.APPROVE
            else RunStatus.PAUSED
        )
        await emit_run_event(
            session=self.session,
            project_id=run.project_id,
            run_id=run.id,
            event_type="run_approved" if decision == ApprovalDecision.APPROVE else "run_rejected",
            payload={"decision": decision.value, "feedback": payload.feedback},
        )
        await self.session.commit()
        return request

    async def pending_request(self, *, run: Run) -> HITLRequest | None:
        return await self.repo.get_pending_for_run(project_id=run.project_id, run_id=run.id)

    async def _pending_request_or_404(
        self,
        *,
        run: Run,
        request_id: str,
        request_type: HITLRequestType,
    ) -> HITLRequest:
        request = await self.repo.get_by_request_id(
            project_id=run.project_id,
            run_id=run.id,
            request_id=request_id,
        )
        if request is None or request.type != request_type:
            raise APIError(
                code="hitl_request_not_found",
                message="HITL request not found",
                status_code=404,
            )
        if request.status != HITLRequestStatus.PENDING:
            raise APIError(
                code="hitl_request_already_answered",
                message="HITL request has already been answered",
                status_code=409,
            )
        return request
