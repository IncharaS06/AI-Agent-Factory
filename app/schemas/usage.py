from pydantic import BaseModel


class UsageRecordResponse(BaseModel):
    id: str
    project_id: str
    run_id: str
    node: str
    tool: str | None
    model: str | None
    tokens_in: int
    tokens_out: int
    total_tokens: int
    cost_usd: float
    latency_ms: float | None


class UsageNodeSummary(BaseModel):
    node: str
    tokens_in: int
    tokens_out: int
    total_tokens: int
    cost_usd: float
    call_count: int


class UsageResponse(BaseModel):
    project_id: str
    run_id: str
    total_tokens: int
    total_cost_usd: float
    by_node: list[UsageNodeSummary]
    records: list[UsageRecordResponse]
