from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession


@dataclass(frozen=True)
class NodeContext:
    project_id: str
    run_id: str
    node: str
    session: AsyncSession | None = None
