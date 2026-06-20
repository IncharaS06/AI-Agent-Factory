from pydantic import BaseModel

from app.db.enums import ResearchSourceKind


class ResearchLogResponse(BaseModel):
    id: str
    project_id: str
    run_id: str
    source_kind: ResearchSourceKind
    source_id: str
    citation: str
    claim: str
    confidence: float | None


class ResearchLogListResponse(BaseModel):
    items: list[ResearchLogResponse]
    total: int
