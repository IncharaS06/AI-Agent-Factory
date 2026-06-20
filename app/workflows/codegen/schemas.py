from pydantic import BaseModel, Field


class GeneratedFile(BaseModel):
    path: str
    content: str
    operation: str = "create"


class TaskCodegenResult(BaseModel):
    task_id: str
    files: list[GeneratedFile] = Field(default_factory=list)
    explanation: str
    passed_review: bool = False
    reviewer_feedback: list[str] = Field(default_factory=list)


class ReviewerReport(BaseModel):
    reviewer: str
    passed: bool
    score: float
    findings: list[str] = Field(default_factory=list)


class BundleManifest(BaseModel):
    run_id: str
    planning_run_id: str
    files_by_task: dict[str, list[str]] = Field(default_factory=dict)
