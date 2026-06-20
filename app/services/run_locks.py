import asyncio
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

_locks: dict[str, asyncio.Lock] = {}
_global_lock = asyncio.Lock()


async def get_project_lock(project_id: str) -> asyncio.Lock:
    async with _global_lock:
        if project_id not in _locks:
            _locks[project_id] = asyncio.Lock()
        return _locks[project_id]


@asynccontextmanager
async def project_lock(project_id: str) -> AsyncGenerator[None, None]:
    lock = await get_project_lock(project_id)
    async with lock:
        yield
