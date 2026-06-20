import json

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from app.api.deps import CurrentUser, DbSession
from app.api.runs import get_run_or_404
from app.db.models import RunEvent
from app.db.repositories.run_events import RunEventRepository
from app.services.sse_bus import sse_bus

router = APIRouter(prefix="/projects/{project_id}/runs/{run_id}", tags=["runs"])


def _format_sse(event: RunEvent) -> str:
    payload = {
        "id": event.id,
        "project_id": event.project_id,
        "run_id": event.run_id,
        "event_type": event.event_type,
        "payload": event.payload_json,
    }
    return f"id: {event.id}\nevent: {event.event_type}\ndata: {json.dumps(payload)}\n\n"


@router.get("/events")
async def stream_run_events(
    project_id: str,
    run_id: str,
    request: Request,
    session: DbSession,
    current_user: CurrentUser,
    replay_only: bool = False,
) -> StreamingResponse:
    await get_run_or_404(
        project_id=project_id,
        run_id=run_id,
        session=session,
        current_user=current_user,
    )
    last_event_id = request.headers.get("Last-Event-ID")
    persisted_events = await RunEventRepository(session).list_by_run(
        project_id=project_id,
        run_id=run_id,
        after_event_id=last_event_id,
    )

    async def event_generator():
        for event in persisted_events:
            yield _format_sse(event)
        if replay_only:
            return
        async for event in sse_bus.subscribe(project_id, run_id):
            if await request.is_disconnected():
                break
            yield _format_sse(event)

    return StreamingResponse(event_generator(), media_type="text/event-stream")
