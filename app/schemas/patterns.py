from pydantic import BaseModel, Field


class PatternBase(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    intent: str = Field(min_length=1)
    structure: str = Field(min_length=1)
    when_to_use: str = Field(min_length=1)
    when_not_to_use: str = Field(min_length=1)
    prerequisites: str = Field(min_length=1)
    references: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    source: str = Field(default="user", max_length=100)


class PatternCreateRequest(PatternBase):
    pass


class PatternUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    intent: str | None = Field(default=None, min_length=1)
    structure: str | None = Field(default=None, min_length=1)
    when_to_use: str | None = Field(default=None, min_length=1)
    when_not_to_use: str | None = Field(default=None, min_length=1)
    prerequisites: str | None = Field(default=None, min_length=1)
    references: list[str] | None = None
    tags: list[str] | None = None
    source: str | None = Field(default=None, max_length=100)


class PatternResponse(BaseModel):
    id: str
    name: str
    intent: str
    structure: str
    when_to_use: str
    when_not_to_use: str
    prerequisites: str
    references: list[str]
    tags: list[str]
    source: str
    version: int


class PatternListResponse(BaseModel):
    items: list[PatternResponse]
    total: int


class PatternSearchRequest(BaseModel):
    query: str = Field(min_length=1)
    tags: list[str] = Field(default_factory=list)
    top_k: int = Field(default=8, ge=1, le=25)


class PatternSearchResult(BaseModel):
    id: str
    name: str
    score: float
    matched_fields: list[str]
    pattern: PatternResponse


class PatternSearchResponse(BaseModel):
    results: list[PatternSearchResult]
