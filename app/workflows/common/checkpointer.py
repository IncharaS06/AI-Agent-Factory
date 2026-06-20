from pathlib import Path
from typing import Any

from app.core.config import Settings, get_settings


async def get_sqlite_checkpointer(settings: Settings | None = None) -> Any:
    """Return LangGraph SQLite checkpointer when dependency is installed.

    Import is lazy because early milestones and tests should remain lightweight.
    Workflow milestones will call this during graph compilation.
    """
    settings = settings or get_settings()
    checkpoint_path = Path(settings.checkpoint_db_path)
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError(
            "LangGraph SQLite checkpointer is unavailable. "
            "Install langgraph-checkpoint-sqlite.",
        ) from exc

    return AsyncSqliteSaver.from_conn_string(str(checkpoint_path))
