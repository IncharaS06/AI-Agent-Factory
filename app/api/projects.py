from fastapi import APIRouter, status

from app.api.deps import CurrentUser, DbSession
from app.core.errors import APIError
from app.db.models import Project
from app.db.repositories.projects import ProjectRepository
from app.schemas.projects import (
    ProjectCreateRequest,
    ProjectListResponse,
    ProjectResponse,
    ProjectUpdateRequest,
)

router = APIRouter(prefix="/projects", tags=["projects"])


def to_project_response(project: Project) -> ProjectResponse:
    return ProjectResponse(
        id=project.id,
        owner_user_id=project.owner_user_id,
        name=project.name,
        description=project.description,
        status=project.status,
    )


async def get_owned_project_or_404(
    *,
    session: DbSession,
    current_user: CurrentUser,
    project_id: str,
) -> Project:
    project = await ProjectRepository(session).get_by_owner(
        project_id=project_id,
        owner_user_id=current_user.id,
    )
    if project is None:
        raise APIError(code="project_not_found", message="Project not found", status_code=404)
    return project


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    payload: ProjectCreateRequest,
    session: DbSession,
    current_user: CurrentUser,
) -> ProjectResponse:
    project = await ProjectRepository(session).create_project(
        owner_user_id=current_user.id,
        name=payload.name,
        description=payload.description,
    )
    await session.commit()
    return to_project_response(project)


@router.get("", response_model=ProjectListResponse)
async def list_projects(session: DbSession, current_user: CurrentUser) -> ProjectListResponse:
    projects = await ProjectRepository(session).list_by_owner(current_user.id)
    return ProjectListResponse(
        items=[to_project_response(project) for project in projects],
        total=len(projects),
    )


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: str,
    session: DbSession,
    current_user: CurrentUser,
) -> ProjectResponse:
    project = await get_owned_project_or_404(
        session=session,
        current_user=current_user,
        project_id=project_id,
    )
    return to_project_response(project)


@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: str,
    payload: ProjectUpdateRequest,
    session: DbSession,
    current_user: CurrentUser,
) -> ProjectResponse:
    project = await get_owned_project_or_404(
        session=session,
        current_user=current_user,
        project_id=project_id,
    )
    project = await ProjectRepository(session).update_project(
        project,
        name=payload.name,
        description=payload.description,
        status=payload.status,
    )
    await session.commit()
    return to_project_response(project)
