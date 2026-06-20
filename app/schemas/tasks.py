from pydantic import BaseModel, Field

from app.db.enums import TaskStatus


class TaskResponse(BaseModel):
    id: str
    project_id: str
    run_id: str
    ordinal: int
    title: str
    description: str
    target_files: list[str]
    acceptance_criteria: list[str]
    dependencies: list[str]
    pattern_refs: list[str]
    requirement_refs: list[str]
    status: TaskStatus
    generated_files: list[str]


class TaskListResponse(BaseModel):
    items: list[TaskResponse]
    total: int


class TaskUpdateRequest(BaseModel):
    ordinal: int | None = Field(default=None, ge=1)
    title: str | None = Field(default=None, min_length=1, max_length=300)
    description: str | None = Field(default=None, min_length=1)
    target_files: list[str] | None = None
    acceptance_criteria: list[str] | None = None
    dependencies: list[str] | None = None
    pattern_refs: list[str] | None = None
    requirement_refs: list[str] | None = None
    status: TaskStatus | None = None
