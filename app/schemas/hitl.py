from typing import Literal

from pydantic import BaseModel, Field

HITLMessageType = Literal[
    "clarification_request",
    "clarification_response",
    "approval_request",
    "approval_response",
    "clarification_failed",
    "run_completed",
    "error",
    "ping",
    "pong",
]


class HITLMessageEnvelope(BaseModel):
    type: HITLMessageType
    request_id: str
    payload: dict = Field(default_factory=dict)


class ClarificationAnswer(BaseModel):
    id: str
    answer: str


class ClarificationResponseRequest(BaseModel):
    request_id: str
    answers: list[ClarificationAnswer]


class ApprovalResponseRequest(BaseModel):
    request_id: str | None = None
    decision: Literal["approve", "reject"] = "approve"
    feedback: str | None = None


class RejectRequest(BaseModel):
    request_id: str | None = None
    feedback: str


class HITLRequestResponse(BaseModel):
    request_id: str
    type: str
    status: str
    payload: dict
    response: dict | None = None
