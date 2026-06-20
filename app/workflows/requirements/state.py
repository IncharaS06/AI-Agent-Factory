import operator
from typing import Annotated, Any, TypedDict

from app.workflows.requirements.schemas import GapAnalysis, RequirementsArtifact, SourceSection


class RequirementsState(TypedDict, total=False):
    project_id: str
    run_id: str
    document_ids: list[str]
    messages: Annotated[list[dict[str, Any]], operator.add]
    source_sections: Annotated[list[SourceSection], operator.add]
    draft_requirements: RequirementsArtifact | None
    gap_analysis: GapAnalysis | None
    clarification_round: int
    pending_questions: list[dict]
    clarification_answers: Annotated[list[dict], operator.add]
    approval_feedback: str | None
    approved: bool
    artifact_paths: dict[str, str]
    errors: Annotated[list[str], operator.add]
