from pydantic import BaseModel, Field


class SelectedPattern(BaseModel):
    pattern_id: str
    name: str
    rationale: str
    requirement_refs: list[str] = Field(default_factory=list)
    citations: list[str] = Field(default_factory=list)


class ResearchFinding(BaseModel):
    source_kind: str
    source_id: str
    citation: str
    claim: str
    confidence: float = 0.8


class ArchitectureArtifact(BaseModel):
    components: list[str] = Field(default_factory=list)
    data_flow: list[str] = Field(default_factory=list)
    agent_topology: list[str] = Field(default_factory=list)
    tool_inventory: list[str] = Field(default_factory=list)
    deployment_considerations: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    selected_patterns: list[str] = Field(default_factory=list)


class PlannedTask(BaseModel):
    id: str
    title: str
    description: str
    target_files: list[str] = Field(default_factory=list)
    acceptance_criteria: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    pattern_refs: list[str] = Field(default_factory=list)
    requirement_refs: list[str] = Field(default_factory=list)


class CriticReport(BaseModel):
    score: float
    passed: bool
    findings: list[str] = Field(default_factory=list)
    required_revisions: list[str] = Field(default_factory=list)
