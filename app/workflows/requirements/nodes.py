import re

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import DocumentStatus, HITLRequestType, RunStatus
from app.db.models import Document, DocumentChunk, DocumentSection
from app.db.repositories.hitl_requests import HITLRequestRepository
from app.db.repositories.runs import RunRepository
from app.services.sse_bus import emit_run_event
from app.workflows.requirements.artifact_renderer import write_requirements_artifacts
from app.workflows.requirements.schemas import (
    GapAnalysis,
    RequirementItem,
    RequirementsArtifact,
    SourceSection,
)
from app.workflows.requirements.state import RequirementsState


def _looks_non_functional(text: str) -> bool:
    lowered = text.lower()
    signals = ["performance", "security", "latency", "availability", "scalability", "jwt"]
    return any(signal in lowered for signal in signals)


def _clean_line(line: str) -> str:
    return line.strip().lstrip("-*").strip()


async def load_document_sections_node(
    state: RequirementsState,
    session: AsyncSession,
) -> RequirementsState:
    project_id = state["project_id"]
    document_ids = state.get("document_ids", [])
    if not document_ids:
        return {"source_sections": []}

    documents_result = await session.execute(
        select(Document).where(
            Document.project_id == project_id,
            Document.id.in_(document_ids),
            Document.parse_status == DocumentStatus.READY,
        ),
    )
    ready_documents = {document.id: document for document in documents_result.scalars().all()}
    if not ready_documents:
        return {"source_sections": []}

    sections_result = await session.execute(
        select(DocumentSection)
        .where(
            DocumentSection.project_id == project_id,
            DocumentSection.document_id.in_(ready_documents.keys()),
        )
        .order_by(DocumentSection.document_id.asc(), DocumentSection.ordinal.asc()),
    )
    sections = list(sections_result.scalars().all())

    chunks_result = await session.execute(
        select(DocumentChunk)
        .where(
            DocumentChunk.project_id == project_id,
            DocumentChunk.document_id.in_(ready_documents.keys()),
        )
        .order_by(DocumentChunk.document_id.asc(), DocumentChunk.ordinal.asc()),
    )
    chunks_by_section: dict[str, list[DocumentChunk]] = {}
    for chunk in chunks_result.scalars().all():
        chunks_by_section.setdefault(chunk.section_id, []).append(chunk)

    source_sections = []
    for section in sections:
        section_text = "\n".join(
            chunk.text for chunk in chunks_by_section.get(section.section_id, [])
        )
        if not section_text:
            section_text = section.text_preview or ""
        source_sections.append(
            SourceSection(
                document_id=section.document_id,
                section_id=section.section_id,
                title=section.title,
                text=section_text,
                page=section.page,
            ),
        )
    return {"source_sections": source_sections}


async def extract_requirements_node(state: RequirementsState) -> RequirementsState:
    source_sections = state.get("source_sections", [])
    artifact = RequirementsArtifact(source_sections=source_sections)
    functional: list[RequirementItem] = []
    non_functional: list[RequirementItem] = []
    req_counter = 1
    nfr_counter = 1

    for section in source_sections:
        title = section.title.lower()
        lines = [_clean_line(line) for line in section.text.splitlines() if _clean_line(line)]
        if "goal" in title:
            artifact.goals.extend(lines)
            continue
        if "persona" in title or "user" in title:
            artifact.personas.extend(lines)
            continue
        if "constraint" in title:
            artifact.constraints.extend(lines)
            continue
        if "out" in title and "scope" in title:
            artifact.out_of_scope.extend(lines)
            continue

        for line in lines:
            if len(line) < 5:
                continue
            if re.match(r"^(req|fr|nfr)[-: ]?\d+", line, flags=re.IGNORECASE) or "require" in title:
                if _looks_non_functional(line) or "non-functional" in title:
                    req_id = f"NFR-{nfr_counter:03d}"
                    nfr_counter += 1
                    non_functional.append(
                        RequirementItem(
                            id=req_id,
                            text=line,
                            category="non_functional",
                            source_section_ids=[section.section_id],
                        ),
                    )
                else:
                    req_id = f"REQ-{req_counter:03d}"
                    req_counter += 1
                    functional.append(
                        RequirementItem(
                            id=req_id,
                            text=line,
                            source_section_ids=[section.section_id],
                        ),
                    )

    if not artifact.goals and source_sections:
        artifact.goals.append("Deliver the system described by the uploaded documents.")
    if not artifact.personas:
        artifact.personas.append("Builder / Engineer")
    artifact.functional_requirements = functional
    artifact.non_functional_requirements = non_functional
    return {"draft_requirements": artifact}


async def self_critique_gap_analysis_node(state: RequirementsState) -> RequirementsState:
    artifact = state.get("draft_requirements")
    questions: list[dict] = []
    missing: list[str] = []
    if artifact is None or not state.get("source_sections"):
        missing.append("No ready uploaded document sections were available.")
        questions.append(
            {
                "id": "q1",
                "question": (
                    "Which uploaded document IDs should be used for requirements gathering?"
                ),
                "context": "The workflow did not receive ready document content.",
            },
        )
    elif not artifact.functional_requirements:
        missing.append("No explicit functional requirements were extracted.")
        questions.append(
            {
                "id": "q1",
                "question": "Please provide the core functional requirements to include.",
                "context": "The uploaded documents did not contain clear requirement lines.",
            },
        )
    if artifact is not None:
        artifact.open_questions = [question["question"] for question in questions]
    return {
        "draft_requirements": artifact,
        "gap_analysis": GapAnalysis(
            missing_information=missing,
            questions=questions,
            risk_level="medium" if questions else "low",
        ),
        "pending_questions": questions,
    }


async def create_clarification_request_node(
    state: RequirementsState,
    session: AsyncSession,
) -> RequirementsState:
    run = await RunRepository(session).get_by_project(
        project_id=state["project_id"],
        run_id=state["run_id"],
    )
    if run is None:
        return {"errors": ["run not found"]}
    request = await HITLRequestRepository(session).create_request(
        project_id=state["project_id"],
        run_id=state["run_id"],
        request_id=f"clarification-{run.id}",
        request_type=HITLRequestType.CLARIFICATION,
        payload={"questions": state.get("pending_questions", [])},
        checkpoint_id=run.checkpoint_thread_id,
    )
    run.status = RunStatus.PAUSED
    await emit_run_event(
        session=session,
        project_id=run.project_id,
        run_id=run.id,
        event_type="clarification_requested",
        payload={"request_id": request.request_id},
    )
    return {}


async def render_requirements_artifacts_node(
    state: RequirementsState,
) -> RequirementsState:
    artifact = state.get("draft_requirements") or RequirementsArtifact()
    paths = write_requirements_artifacts(
        project_id=state["project_id"],
        run_id=state["run_id"],
        requirements=artifact,
    )
    return {"artifact_paths": paths, "draft_requirements": artifact}


async def request_approval_node(
    state: RequirementsState,
    session: AsyncSession,
) -> RequirementsState:
    run = await RunRepository(session).get_by_project(
        project_id=state["project_id"],
        run_id=state["run_id"],
    )
    if run is None:
        return {"errors": ["run not found"]}
    run.status = RunStatus.AWAITING_APPROVAL
    run.current_node = "approval"
    run.output_json = {
        "requirements": state["draft_requirements"].model_dump(mode="json"),
        "artifact_paths": state.get("artifact_paths", {}),
    }
    await HITLRequestRepository(session).create_request(
        project_id=run.project_id,
        run_id=run.id,
        request_id=f"approval-{run.id}",
        request_type=HITLRequestType.APPROVAL,
        payload={"artifact": state.get("artifact_paths", {})},
        checkpoint_id=run.checkpoint_thread_id,
    )
    await emit_run_event(
        session=session,
        project_id=run.project_id,
        run_id=run.id,
        event_type="approval_requested",
        payload={"request_id": f"approval-{run.id}", "artifact": state.get("artifact_paths", {})},
    )
    return {"approved": False}


def needs_clarification(state: RequirementsState) -> str:
    questions = state.get("pending_questions", [])
    round_count = state.get("clarification_round", 0)
    return "clarify" if questions and round_count < 3 else "render"
