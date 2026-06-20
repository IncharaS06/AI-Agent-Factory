import uuid

import pytest
from sqlalchemy import select

from app.db.enums import ProjectStatus
from app.db.models import Project, User
from app.db.session import create_database_schema, get_sessionmaker, ping_database


@pytest.mark.asyncio
async def test_database_ping_works():
    assert await ping_database() is True


@pytest.mark.asyncio
async def test_database_can_persist_user_and_project():
    await create_database_schema()
    unique_id = uuid.uuid4()
    email = f"db-test-{unique_id}@example.com"
    project_name = f"DB Test Project {unique_id}"
    async_session = get_sessionmaker()
    async with async_session() as session:
        user = User(email=email, password_hash="hash")
        session.add(user)
        await session.flush()

        project = Project(
            owner_user_id=user.id,
            name=project_name,
            description="Created by database unit test",
        )
        session.add(project)
        await session.commit()

    async with async_session() as session:
        result = await session.execute(select(Project).where(Project.name == project_name))
        saved_project = result.scalar_one()

    assert saved_project.status == ProjectStatus.DRAFT
    assert saved_project.owner_user_id == user.id
