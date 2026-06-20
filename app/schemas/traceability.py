from pydantic import BaseModel


class DocumentSectionRequirementLink(BaseModel):
    document_id: str
    section_id: str
    requirement_id: str


class RequirementPatternLink(BaseModel):
    requirement_id: str
    pattern_name: str


class RequirementTaskLink(BaseModel):
    requirement_id: str
    task_id: str


class TaskGeneratedFileLink(BaseModel):
    task_id: str
    file_path: str


class TraceabilityResponse(BaseModel):
    project_id: str
    document_sections_to_requirements: list[DocumentSectionRequirementLink]
    requirements_to_patterns: list[RequirementPatternLink]
    requirements_to_tasks: list[RequirementTaskLink]
    tasks_to_files: list[TaskGeneratedFileLink]
