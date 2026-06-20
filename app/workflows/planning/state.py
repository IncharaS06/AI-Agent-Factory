import operator
from typing import Annotated, Any, Literal, TypedDict

from app.workflows.planning.schemas import (
    ArchitectureArtifact,
    CriticReport,
    PlannedTask,
    ResearchFinding,
    SelectedPattern,
)


class PlanningState(TypedDict, total=False):
    project_id: str
    run_id: str
    requirements: dict[str, Any]
    requirements_run_id: str
    route: Literal["lightweight", "heavyweight"]
    complexity_score: float
    selected_patterns: list[SelectedPattern]
    research_findings: Annotated[list[ResearchFinding], operator.add]
    architecture: ArchitectureArtifact
    tasks: list[PlannedTask]
    critic_iteration: int
    critic_report: CriticReport
    artifact_paths: dict[str, str]
    approved: bool
    errors: Annotated[list[str], operator.add]
