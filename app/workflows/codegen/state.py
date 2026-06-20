import operator
from typing import Annotated, TypedDict

from app.workflows.codegen.schemas import ReviewerReport, TaskCodegenResult


class CodegenState(TypedDict, total=False):
    project_id: str
    run_id: str
    planning_run_id: str
    task_ids: list[str]
    current_task_index: int
    task_results: Annotated[list[TaskCodegenResult], operator.add]
    reviewer_reports: Annotated[list[ReviewerReport], operator.add]
    bundle_path: str
    manifest_path: str
    artifact_paths: dict[str, str]
    approved: bool
    errors: Annotated[list[str], operator.add]
