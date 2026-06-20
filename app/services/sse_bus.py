import asyncio
from collections import defaultdict
from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import RunEvent
from app.db.repositories.run_events import RunEventRepository

RunKey = tuple[str, str]


class SSEBus:
    """Single-process SSE fan-out bus.

    This is intentionally in-memory for assignment scope. On restart, live
    subscribers are lost, but persisted `run_events` allow replay.
    """

    def __init__(self) -> None:
        self._queues: dict[RunKey, set[asyncio.Queue[RunEvent]]] = defaultdict(set)
        self._lock = asyncio.Lock()

    async def publish(self, event: RunEvent) -> None:
        key = (event.project_id, event.run_id)
        async with self._lock:
            queues = list(self._queues.get(key, set()))
        for queue in queues:
            await queue.put(event)

    async def subscribe(self, project_id: str, run_id: str) -> AsyncGenerator[RunEvent, None]:
        key = (project_id, run_id)
        queue: asyncio.Queue[RunEvent] = asyncio.Queue()
        async with self._lock:
            self._queues[key].add(queue)
        try:
            while True:
                yield await queue.get()
        finally:
            async with self._lock:
                self._queues[key].discard(queue)
                if not self._queues[key]:
                    self._queues.pop(key, None)


sse_bus = SSEBus()


async def emit_run_event(
    *,
    session: AsyncSession,
    project_id: str,
    run_id: str,
    event_type: str,
    payload: dict,
    commit: bool = False,
) -> RunEvent:
    event = await RunEventRepository(session).create_event(
        project_id=project_id,
        run_id=run_id,
        event_type=event_type,
        payload=payload,
    )
    if commit:
        await session.commit()
    await sse_bus.publish(event)
    return event
