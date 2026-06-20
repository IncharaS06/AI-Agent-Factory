from pydantic import BaseModel, Field

from app.db.enums import ProjectStatus


class ProjectCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)


class ProjectUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    status: ProjectStatus | None = None


class ProjectResponse(BaseModel):
    id: str
    owner_user_id: str
    name: str
    description: str | None
    status: ProjectStatus


class ProjectListResponse(BaseModel):
    items: list[ProjectResponse]
    total: int
