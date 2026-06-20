from pydantic import BaseModel, Field


class RunEventResponse(BaseModel):
    id: str
    project_id: str
    run_id: str
    event_type: str
    payload: dict = Field(default_factory=dict)


class RunEventCreate(BaseModel):
    event_type: str
    payload: dict = Field(default_factory=dict)
