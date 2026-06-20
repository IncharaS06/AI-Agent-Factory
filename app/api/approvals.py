from typing import Annotated

from fastapi import APIRouter, Body

from app.api.deps import CurrentUser, DbSession
from app.api.runs import get_run_or_404
from app.schemas.hitl import ApprovalResponseRequest, ClarificationResponseRequest, RejectRequest
from app.services.hitl_manager import HITLManager

router = APIRouter(prefix="/projects/{project_id}/runs/{run_id}", tags=["hitl"])


@router.post("/clarifications")
async def answer_clarification(
    project_id: str,
    run_id: str,
    payload: ClarificationResponseRequest,
    session: DbSession,
    current_user: CurrentUser,
) -> dict:
    run = await get_run_or_404(
        project_id=project_id,
        run_id=run_id,
        session=session,
        current_user=current_user,
    )
    request = await HITLManager(session).respond_to_clarification(run=run, payload=payload)
    return {"request_id": request.request_id, "status": request.status.value}


@router.post("/approve")
async def approve_run(
    project_id: str,
    run_id: str,
    session: DbSession,
    current_user: CurrentUser,
    payload: Annotated[ApprovalResponseRequest | None, Body()] = None,
) -> dict:
    run = await get_run_or_404(
        project_id=project_id,
        run_id=run_id,
        session=session,
        current_user=current_user,
    )
    approval_payload = payload or ApprovalResponseRequest(decision="approve")
    approval_payload.decision = "approve"
    await HITLManager(session).respond_to_approval(
        run=run,
        actor_user_id=current_user.id,
        payload=approval_payload,
    )
    return {"run_id": run.id, "status": run.status.value}


@router.post("/reject")
async def reject_run(
    project_id: str,
    run_id: str,
    payload: RejectRequest,
    session: DbSession,
    current_user: CurrentUser,
) -> dict:
    run = await get_run_or_404(
        project_id=project_id,
        run_id=run_id,
        session=session,
        current_user=current_user,
    )
    approval_payload = ApprovalResponseRequest(
        request_id=payload.request_id,
        decision="reject",
        feedback=payload.feedback,
    )
    await HITLManager(session).respond_to_approval(
        run=run,
        actor_user_id=current_user.id,
        payload=approval_payload,
    )
    return {"run_id": run.id, "status": run.status.value}
