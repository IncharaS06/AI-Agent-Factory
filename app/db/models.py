from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, IDMixin, TimestampMixin
from app.db.enums import (
    ApprovalDecision,
    DocumentStatus,
    HITLRequestStatus,
    HITLRequestType,
    ProjectStatus,
    ResearchSourceKind,
    RunStatus,
    TaskStatus,
    WorkflowName,
)


class User(IDMixin, TimestampMixin, Base):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(320), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    projects: Mapped[list["Project"]] = relationship(back_populates="owner")


class Project(IDMixin, TimestampMixin, Base):
    __tablename__ = "projects"

    owner_user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[ProjectStatus] = mapped_column(
        Enum(ProjectStatus),
        default=ProjectStatus.DRAFT,
        nullable=False,
        index=True,
    )

    owner: Mapped[User] = relationship(back_populates="projects")
    documents: Mapped[list["Document"]] = relationship(back_populates="project")
    runs: Mapped[list["Run"]] = relationship(back_populates="project")


class Document(IDMixin, TimestampMixin, Base):
    __tablename__ = "documents"
    __table_args__ = (
        Index("ix_documents_project_hash", "project_id", "content_hash", unique=True),
    )

    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), index=True, nullable=False)
    filename: Mapped[str] = mapped_column(String(500), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(200), nullable=False)
    kind: Mapped[str] = mapped_column(String(50), default="other", nullable=False)
    content_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    parse_status: Mapped[DocumentStatus] = mapped_column(
        Enum(DocumentStatus),
        default=DocumentStatus.PENDING,
        nullable=False,
        index=True,
    )
    section_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    chunk_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error: Mapped[str | None] = mapped_column(Text)

    project: Mapped[Project] = relationship(back_populates="documents")
    sections: Mapped[list["DocumentSection"]] = relationship(back_populates="document")
    chunks: Mapped[list["DocumentChunk"]] = relationship(back_populates="document")


class DocumentSection(IDMixin, TimestampMixin, Base):
    __tablename__ = "document_sections"
    __table_args__ = (
        Index("ix_document_sections_project_document", "project_id", "document_id"),
        Index("ix_document_sections_project_section", "project_id", "section_id"),
    )

    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), index=True, nullable=False)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"), index=True, nullable=False)
    section_id: Mapped[str] = mapped_column(String(100), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    page: Mapped[int | None] = mapped_column(Integer)
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)
    text_preview: Mapped[str | None] = mapped_column(Text)

    document: Mapped[Document] = relationship(back_populates="sections")


class DocumentChunk(IDMixin, TimestampMixin, Base):
    __tablename__ = "document_chunks"
    __table_args__ = (
        Index("ix_document_chunks_project_document", "project_id", "document_id"),
        Index("ix_document_chunks_project_section", "project_id", "section_id"),
        Index("ix_document_chunks_project_chunk", "project_id", "chunk_id", unique=True),
    )

    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), index=True, nullable=False)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"), index=True, nullable=False)
    section_id: Mapped[str] = mapped_column(String(100), nullable=False)
    chunk_id: Mapped[str] = mapped_column(String(120), nullable=False)
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)

    document: Mapped[Document] = relationship(back_populates="chunks")


class Pattern(IDMixin, TimestampMixin, Base):
    __tablename__ = "patterns"

    name: Mapped[str] = mapped_column(String(200), unique=True, index=True, nullable=False)
    intent: Mapped[str] = mapped_column(Text, nullable=False)
    structure: Mapped[str] = mapped_column(Text, nullable=False)
    when_to_use: Mapped[str] = mapped_column(Text, nullable=False)
    when_not_to_use: Mapped[str] = mapped_column(Text, nullable=False)
    prerequisites: Mapped[str] = mapped_column(Text, nullable=False)
    references_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    tags_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    source: Mapped[str] = mapped_column(String(100), default="seed", nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Run(IDMixin, TimestampMixin, Base):
    __tablename__ = "runs"
    __table_args__ = (
        Index("ix_runs_project_workflow_status", "project_id", "workflow_name", "status"),
        Index("ix_runs_project_idempotency", "project_id", "idempotency_key", unique=True),
    )

    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), index=True, nullable=False)
    workflow_name: Mapped[WorkflowName] = mapped_column(Enum(WorkflowName), nullable=False)
    status: Mapped[RunStatus] = mapped_column(
        Enum(RunStatus),
        default=RunStatus.QUEUED,
        nullable=False,
        index=True,
    )
    current_node: Mapped[str | None] = mapped_column(String(200))
    checkpoint_thread_id: Mapped[str | None] = mapped_column(String(300), index=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(200))
    input_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    output_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    snapshotted_patterns_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )
    token_total: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    cost_total_usd: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    last_error: Mapped[str | None] = mapped_column(Text)

    project: Mapped[Project] = relationship(back_populates="runs")
    tasks: Mapped[list["Task"]] = relationship(back_populates="run")


class Task(IDMixin, TimestampMixin, Base):
    __tablename__ = "tasks"
    __table_args__ = (Index("ix_tasks_project_run_ordinal", "project_id", "run_id", "ordinal"),)

    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), index=True, nullable=False)
    run_id: Mapped[str] = mapped_column(ForeignKey("runs.id"), index=True, nullable=False)
    ordinal: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    target_files_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    acceptance_criteria_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    dependencies_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    pattern_refs_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    requirement_refs_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    status: Mapped[TaskStatus] = mapped_column(
        Enum(TaskStatus),
        default=TaskStatus.PENDING,
        nullable=False,
        index=True,
    )
    generated_files_json: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)

    run: Mapped[Run] = relationship(back_populates="tasks")


class Approval(IDMixin, TimestampMixin, Base):
    __tablename__ = "approvals"
    __table_args__ = (Index("ix_approvals_project_run", "project_id", "run_id"),)

    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), index=True, nullable=False)
    run_id: Mapped[str] = mapped_column(ForeignKey("runs.id"), index=True, nullable=False)
    request_id: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    stage: Mapped[str] = mapped_column(String(100), nullable=False)
    decision: Mapped[ApprovalDecision] = mapped_column(Enum(ApprovalDecision), nullable=False)
    feedback: Mapped[str | None] = mapped_column(Text)
    actor_user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)


class HITLRequest(IDMixin, TimestampMixin, Base):
    __tablename__ = "hitl_requests"
    __table_args__ = (
        Index("ix_hitl_project_run_request", "project_id", "run_id", "request_id", unique=True),
    )

    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), index=True, nullable=False)
    run_id: Mapped[str] = mapped_column(ForeignKey("runs.id"), index=True, nullable=False)
    request_id: Mapped[str] = mapped_column(String(100), nullable=False)
    type: Mapped[HITLRequestType] = mapped_column(Enum(HITLRequestType), nullable=False)
    status: Mapped[HITLRequestStatus] = mapped_column(
        Enum(HITLRequestStatus),
        default=HITLRequestStatus.PENDING,
        nullable=False,
        index=True,
    )
    payload_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    response_json: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    checkpoint_id: Mapped[str | None] = mapped_column(String(200))
    answered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class RunEvent(IDMixin, TimestampMixin, Base):
    __tablename__ = "run_events"
    __table_args__ = (Index("ix_run_events_project_run", "project_id", "run_id"),)

    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), index=True, nullable=False)
    run_id: Mapped[str] = mapped_column(ForeignKey("runs.id"), index=True, nullable=False)
    event_type: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    payload_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)


class UsageRecord(IDMixin, TimestampMixin, Base):
    __tablename__ = "usage"
    __table_args__ = (Index("ix_usage_project_run_node", "project_id", "run_id", "node"),)

    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), index=True, nullable=False)
    run_id: Mapped[str] = mapped_column(ForeignKey("runs.id"), index=True, nullable=False)
    node: Mapped[str] = mapped_column(String(200), nullable=False)
    tool: Mapped[str | None] = mapped_column(String(200))
    model: Mapped[str | None] = mapped_column(String(200))
    tokens_in: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    tokens_out: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    cost_usd: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    latency_ms: Mapped[float | None] = mapped_column(Float)


class ResearchLog(IDMixin, TimestampMixin, Base):
    __tablename__ = "research_logs"
    __table_args__ = (Index("ix_research_project_run", "project_id", "run_id"),)

    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), index=True, nullable=False)
    run_id: Mapped[str] = mapped_column(ForeignKey("runs.id"), index=True, nullable=False)
    source_kind: Mapped[ResearchSourceKind] = mapped_column(
        Enum(ResearchSourceKind),
        nullable=False,
    )
    source_id: Mapped[str] = mapped_column(String(500), nullable=False)
    citation: Mapped[str] = mapped_column(String(1000), nullable=False)
    claim: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float | None] = mapped_column(Float)


class TraceabilityLink(IDMixin, TimestampMixin, Base):
    __tablename__ = "traceability_links"
    __table_args__ = (Index("ix_traceability_project_run", "project_id", "run_id"),)

    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), index=True, nullable=False)
    run_id: Mapped[str | None] = mapped_column(ForeignKey("runs.id"), index=True)
    source_type: Mapped[str] = mapped_column(String(100), nullable=False)
    source_id: Mapped[str] = mapped_column(String(500), nullable=False)
    target_type: Mapped[str] = mapped_column(String(100), nullable=False)
    target_id: Mapped[str] = mapped_column(String(500), nullable=False)
    relation: Mapped[str] = mapped_column(String(100), nullable=False)


class Artifact(IDMixin, TimestampMixin, Base):
    __tablename__ = "artifacts"
    __table_args__ = (Index("ix_artifacts_project_run", "project_id", "run_id"),)

    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), index=True, nullable=False)
    run_id: Mapped[str] = mapped_column(ForeignKey("runs.id"), index=True, nullable=False)
    artifact_type: Mapped[str] = mapped_column(String(100), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(200), default="application/octet-stream")
    size_bytes: Mapped[int | None] = mapped_column(Integer)
