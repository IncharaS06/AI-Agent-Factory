from enum import StrEnum


class ProjectStatus(StrEnum):
    DRAFT = "draft"
    READY = "ready"
    RUNNING = "running"
    ARCHIVED = "archived"
    COMPLETED = "completed"


class DocumentStatus(StrEnum):
    PENDING = "pending"
    PARSING = "parsing"
    READY = "ready"
    FAILED = "failed"


class WorkflowName(StrEnum):
    REQUIREMENTS = "requirements"
    PLANNING = "planning"
    CODEGEN = "codegen"


class RunStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    PAUSED = "paused"
    AWAITING_APPROVAL = "awaiting_approval"
    COMPLETED = "completed"
    FAILED = "failed"
    FAILED_COST_CEILING = "failed_cost_ceiling"


class TaskStatus(StrEnum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class ApprovalDecision(StrEnum):
    APPROVE = "approve"
    REJECT = "reject"


class HITLRequestType(StrEnum):
    CLARIFICATION = "clarification"
    APPROVAL = "approval"


class HITLRequestStatus(StrEnum):
    PENDING = "pending"
    ANSWERED = "answered"
    EXPIRED = "expired"


class ResearchSourceKind(StrEnum):
    DOC = "doc"
    KB = "kb"
    WEB = "web"
    LLM = "llm"
