from pydantic import BaseModel, Field


class SourceSection(BaseModel):
    document_id: str
    section_id: str
    title: str
    text: str
    page: int | None = None


class RequirementItem(BaseModel):
    id: str
    text: str
    category: str = "functional"
    source_section_ids: list[str] = Field(default_factory=list)


class GapAnalysis(BaseModel):
    missing_information: list[str] = Field(default_factory=list)
    ambiguities: list[str] = Field(default_factory=list)
    conflicts: list[str] = Field(default_factory=list)
    questions: list[dict] = Field(default_factory=list)
    risk_level: str = "low"


class RequirementsArtifact(BaseModel):
    goals: list[str] = Field(default_factory=list)
    personas: list[str] = Field(default_factory=list)
    functional_requirements: list[RequirementItem] = Field(default_factory=list)
    non_functional_requirements: list[RequirementItem] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    out_of_scope: list[str] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)
    source_sections: list[SourceSection] = Field(default_factory=list)


class RequirementsWorkflowOutput(BaseModel):
    requirements: RequirementsArtifact
    artifact_paths: dict[str, str]
