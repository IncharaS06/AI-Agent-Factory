from app.db import models as _models  # noqa: F401
from app.db.session import create_database_schema


async def init_db() -> None:
    await create_database_schema()
