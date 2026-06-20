from pydantic import BaseModel, Field

from app.db.enums import RunStatus, WorkflowName


class RunResponse(BaseModel):
    id: str
    project_id: str
    workflow_name: WorkflowName
    status: RunStatus
    current_node: str | None
    checkpoint_thread_id: str | None
    input_json: dict
    output_json: dict
    token_total: int
    cost_total_usd: float
    last_error: str | None


class RunListResponse(BaseModel):
    items: list[RunResponse]
    total: int


class RunCreatedResponse(BaseModel):
    run_id: str
    project_id: str
    workflow_name: WorkflowName
    status: RunStatus
    run_url: str
    events_url: str
    hitl_ws_url: str


class WorkflowTriggerRequest(BaseModel):
    input: dict = Field(default_factory=dict)


class WorkflowTriggerResponse(RunCreatedResponse):
    pass
