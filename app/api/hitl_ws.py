from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect
from pydantic import ValidationError

from app.core.security import decode_access_token
from app.db.enums import HITLRequestType
from app.db.repositories.projects import ProjectRepository
from app.db.repositories.runs import RunRepository
from app.db.repositories.users import UserRepository
from app.db.session import get_sessionmaker
from app.schemas.hitl import (
    ApprovalResponseRequest,
    ClarificationResponseRequest,
    HITLMessageEnvelope,
)
from app.services.hitl_manager import HITLManager, hitl_request_to_envelope
from app.services.websocket_manager import websocket_manager

router = APIRouter(tags=["hitl"])


@router.websocket("/projects/{project_id}/runs/{run_id}/hitl")
async def hitl_websocket(
    websocket: WebSocket,
    project_id: str,
    run_id: str,
    token: str | None = Query(default=None),
) -> None:
    if token is None:
        await websocket.close(code=4401, reason="Missing token")
        return

    async_session = get_sessionmaker()
    async with async_session() as session:
        try:
            payload = decode_access_token(token)
        except Exception:  # noqa: BLE001 - handshake must close, not return HTTP JSON
            await websocket.close(code=4401, reason="Invalid token")
            return

        user = await UserRepository(session).get(payload["sub"])
        if user is None or not user.is_active:
            await websocket.close(code=4401, reason="Invalid token")
            return

        project = await ProjectRepository(session).get_by_owner(
            project_id=project_id,
            owner_user_id=user.id,
        )
        if project is None:
            await websocket.close(code=4403, reason="Project not accessible")
            return

        run = await RunRepository(session).get_by_project(project_id=project_id, run_id=run_id)
        if run is None:
            await websocket.close(code=4404, reason="Run not found")
            return

        await websocket.accept()
        await websocket_manager.connect(project_id=project_id, run_id=run_id, websocket=websocket)
        manager = HITLManager(session)
        pending = await manager.pending_request(run=run)
        if pending is not None:
            await websocket.send_json(hitl_request_to_envelope(pending).model_dump())

        try:
            while True:
                raw_message = await websocket.receive_json()
                try:
                    message = HITLMessageEnvelope.model_validate(raw_message)
                except ValidationError as exc:
                    await websocket.send_json(
                        _error_message("invalid_message", {"errors": exc.errors()}),
                    )
                    await websocket.close(code=4400, reason="Invalid message")
                    return

                if message.type == "pong":
                    continue

                pending = await manager.pending_request(run=run)
                if pending is None:
                    await websocket.send_json(_error_message("unexpected_message", {}))
                    await websocket.close(code=4400, reason="Unexpected message")
                    return

                if (
                    pending.type == HITLRequestType.CLARIFICATION
                    and message.type == "clarification_response"
                ):
                    payload = ClarificationResponseRequest(
                        request_id=message.request_id,
                        **message.payload,
                    )
                    await manager.respond_to_clarification(run=run, payload=payload)
                    await websocket.send_json(
                        {
                            "type": "run_completed",
                            "request_id": message.request_id,
                            "payload": {"status": run.status.value},
                        },
                    )
                    continue

                if pending.type == HITLRequestType.APPROVAL and message.type == "approval_response":
                    payload = ApprovalResponseRequest(
                        request_id=message.request_id,
                        **message.payload,
                    )
                    await manager.respond_to_approval(
                        run=run,
                        actor_user_id=user.id,
                        payload=payload,
                    )
                    await websocket.send_json(
                        {
                            "type": "run_completed",
                            "request_id": message.request_id,
                            "payload": {"status": run.status.value},
                        },
                    )
                    continue

                await websocket.send_json(_error_message("unexpected_message", {}))
                await websocket.close(code=4400, reason="Unexpected message")
                return
        except WebSocketDisconnect:
            return
        finally:
            websocket_manager.disconnect(project_id=project_id, run_id=run_id, websocket=websocket)


def _error_message(code: str, details: dict) -> dict:
    return {
        "type": "error",
        "request_id": "error",
        "payload": {
            "code": code,
            "message": code.replace("_", " "),
            "details": details,
        },
    }
