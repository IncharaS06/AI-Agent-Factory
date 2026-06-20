from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import HITLRequestType, ResearchSourceKind, RunStatus, TaskStatus, WorkflowName
from app.db.models import ResearchLog, Run, Task
from app.db.repositories.hitl_requests import HITLRequestRepository
from app.db.repositories.patterns import PatternRepository
from app.db.repositories.research_logs import ResearchLogRepository
from app.db.repositories.runs import RunRepository
from app.db.repositories.tasks import TaskRepository
from app.services.sse_bus import emit_run_event
from app.services.vector_store import DocumentVectorStore, PatternVectorStore
from app.workflows.planning.artifact_renderer import write_planning_artifacts
from app.workflows.planning.schemas import (
    ArchitectureArtifact,
    CriticReport,
    PlannedTask,
    ResearchFinding,
    SelectedPattern,
)
from app.workflows.planning.state import PlanningState


async def load_requirements_node(state: PlanningState, session: AsyncSession) -> PlanningState:
    result = await session.execute(
        select(Run)
        .where(
            Run.project_id == state["project_id"],
            Run.workflow_name == WorkflowName.REQUIREMENTS,
            Run.status == RunStatus.COMPLETED,
        )
        .order_by(Run.created_at.desc()),
    )
    requirements_run = result.scalars().first()
    if requirements_run is None:
        return {"errors": ["No approved requirements run found."]}
    return {
        "requirements": requirements_run.output_json.get("requirements", {}),
        "requirements_run_id": requirements_run.id,
    }


def route_complexity_node(state: PlanningState) -> PlanningState:
    requirements = _all_requirements(state.get("requirements", {}))
    score = min(1.0, len(requirements) / 10)
    route = "heavyweight" if len(requirements) >= 5 else "lightweight"
    return {"complexity_score": score, "route": route}


async def select_patterns_node(state: PlanningState, session: AsyncSession) -> PlanningState:
    requirements = _all_requirements(state.get("requirements", {}))
    requirement_ids = [item.get("id", "REQ") for item in requirements]
    patterns = await PatternRepository(session).list_active()
    by_name = {pattern.name: pattern for pattern in patterns}
    selected_names = ["Planner-Executor", "RAG", "Reflection"]
    if state.get("route") == "heavyweight":
        selected_names.extend(["Router", "Critic-Refine"])
    selected: list[SelectedPattern] = []
    snapshots = []
    for name in selected_names:
        pattern = by_name.get(name)
        if pattern is None:
            continue
        selected.append(
            SelectedPattern(
                pattern_id=pattern.id,
                name=pattern.name,
                rationale=f"Selected because requirements need {pattern.intent.lower()}",
                requirement_refs=requirement_ids or ["general"],
                citations=[f"[kb:{pattern.name}]"],
            ),
        )
        snapshots.append(
            {
                "id": pattern.id,
                "name": pattern.name,
                "version": pattern.version,
                "structure": pattern.structure,
                "prerequisites": pattern.prerequisites,
            },
        )
    run = await RunRepository(session).get_by_project(
        project_id=state["project_id"],
        run_id=state["run_id"],
    )
    if run is not None:
        run.snapshotted_patterns_json = snapshots
    return {"selected_patterns": selected}


async def research_node(state: PlanningState, session: AsyncSession) -> PlanningState:
    project_id = state["project_id"]
    run_id = state["run_id"]
    query = " ".join(
        item.get("text", "") for item in _all_requirements(state.get("requirements", {}))
    )
    findings: list[ResearchFinding] = []
    repo = ResearchLogRepository(session)

    for result in DocumentVectorStore().search_documents(
        project_id=project_id,
        query=query,
        top_k=3,
    ):
        finding = ResearchFinding(
            source_kind="doc",
            source_id=result.section_id,
            citation=f"[doc:{result.section_id}]",
            claim=f"Relevant uploaded document section: {result.section_title}",
            confidence=max(0.1, result.score),
        )
        findings.append(finding)
        await _persist_finding(repo, project_id, run_id, finding)

    for hit in PatternVectorStore().search_patterns(query=query or "agentic planning", top_k=3):
        finding = ResearchFinding(
            source_kind="kb",
            source_id=hit.pattern_id,
            citation=f"[kb:{hit.name}]",
            claim=f"Pattern KB suggests {hit.name} for this planning problem.",
            confidence=max(0.1, hit.score),
        )
        findings.append(finding)
        await _persist_finding(repo, project_id, run_id, finding)

    web_finding = ResearchFinding(
        source_kind="web",
        source_id="local-web-search-placeholder",
        citation="[web:local-web-search-placeholder]",
        claim="Web search is represented by a safe pluggable provider placeholder.",
        confidence=0.5,
    )
    llm_finding = ResearchFinding(
        source_kind="llm",
        source_id="local-llm-knowledge",
        citation="[llm]",
        claim="General software projects benefit from ordered tasks and acceptance criteria.",
        confidence=0.7,
    )
    for finding in [web_finding, llm_finding]:
        findings.append(finding)
        await _persist_finding(repo, project_id, run_id, finding)
    return {"research_findings": findings}


def architect_node(state: PlanningState) -> PlanningState:
    selected = [pattern.name for pattern in state.get("selected_patterns", [])]
    architecture = ArchitectureArtifact(
        components=[
            "FastAPI REST API",
            "SQLite persistence layer",
            "Project-scoped FileStore",
            "ChromaDB vector retrieval",
            "LangGraph workflow orchestrator",
        ],
        data_flow=[
            "Documents are uploaded, parsed, chunked, embedded, and retrieved by project.",
            "Approved requirements drive pattern selection and task planning.",
            "Approved tasks feed code generation in dependency order.",
        ],
        agent_topology=[
            "Pattern Selector, Researcher, Architect, Planner, and Critic agents.",
            "Planner creates a code-ready plan; executor workflows consume tasks later.",
        ],
        tool_inventory=["Document RAG", "Pattern KB search", "Web search provider", "FileStore"],
        deployment_considerations=["Local-first SQLite/ChromaDB deployment."],
        risks=["Local LLM JSON reliability requires Pydantic validation and retries."],
        selected_patterns=selected,
    )
    return {"architecture": architecture}


def planner_node(state: PlanningState) -> PlanningState:
    requirements = _all_requirements(state.get("requirements", {}))
    selected = [pattern.name for pattern in state.get("selected_patterns", [])]
    task_prefix = state["run_id"][:8]
    task_001 = f"{task_prefix}-TASK-001"
    task_002 = f"{task_prefix}-TASK-002"
    task_003 = f"{task_prefix}-TASK-003"
    tasks: list[PlannedTask] = [
        PlannedTask(
            id=task_001,
            title="Implement project foundation and configuration",
            description=(
                "Create settings, database setup, auth dependencies, "
                "and project-scoped services."
            ),
            target_files=["app/core/config.py", "app/db/session.py", "app/api/deps.py"],
            acceptance_criteria=[
                "Configuration is environment-driven",
                "JWT-protected routes work",
            ],
            dependencies=[],
            pattern_refs=["Planner-Executor"],
            requirement_refs=_requirement_ids(requirements),
        ),
        PlannedTask(
            id=task_002,
            title="Implement document RAG and Pattern KB integration",
            description="Index uploaded documents and patterns into ChromaDB with project filters.",
            target_files=["app/services/vector_store.py", "app/services/pattern_kb.py"],
            acceptance_criteria=[
                "Document retrieval filters by project_id",
                "Pattern search returns ranked matches",
            ],
            dependencies=[task_001],
            pattern_refs=[name for name in selected if name in {"RAG", "Tool-Use"}] or ["RAG"],
            requirement_refs=_requirement_ids(requirements),
        ),
        PlannedTask(
            id=task_003,
            title="Implement workflow orchestration and approval gates",
            description="Build LangGraph workflows with SSE progress and WebSocket HITL approvals.",
            target_files=["app/workflows/", "app/api/hitl_ws.py", "app/services/sse_bus.py"],
            acceptance_criteria=["Runs pause for approval", "SSE emits node telemetry"],
            dependencies=[task_002],
            pattern_refs=[
                name for name in selected if name in {"Reflection", "Router", "Critic-Refine"}
            ],
            requirement_refs=_requirement_ids(requirements),
        ),
    ]
    return {"tasks": tasks}


def critic_node(state: PlanningState) -> PlanningState:
    requirements = _all_requirements(state.get("requirements", {}))
    tasks = state.get("tasks", [])
    covered = set()
    for task in tasks:
        covered.update(task.requirement_refs)
    required = set(_requirement_ids(requirements))
    findings = []
    if required and not required.issubset(covered):
        findings.append("Not every requirement maps to at least one task.")
    task_ids = [task.id for task in tasks]
    for index, task in enumerate(tasks):
        previous = set(task_ids[:index])
        if any(dep not in previous for dep in task.dependencies):
            findings.append(f"Task {task.id} has a forward or unknown dependency.")
    passed = not findings
    return {
        "critic_iteration": state.get("critic_iteration", 0) + 1,
        "critic_report": CriticReport(
            score=0.9 if passed else 0.5,
            passed=passed,
            findings=findings,
            required_revisions=findings,
        ),
    }


async def persist_plan_node(state: PlanningState, session: AsyncSession) -> PlanningState:
    project_id = state["project_id"]
    run_id = state["run_id"]
    tasks = state.get("tasks", [])
    task_models = [
        Task(
            id=task.id,
            project_id=project_id,
            run_id=run_id,
            ordinal=index + 1,
            title=task.title,
            description=task.description,
            target_files_json=task.target_files,
            acceptance_criteria_json=task.acceptance_criteria,
            dependencies_json=task.dependencies,
            pattern_refs_json=task.pattern_refs,
            requirement_refs_json=task.requirement_refs,
            status=TaskStatus.PENDING,
        )
        for index, task in enumerate(tasks)
    ]
    await TaskRepository(session).replace_tasks(
        project_id=project_id,
        run_id=run_id,
        tasks=task_models,
    )
    paths = write_planning_artifacts(
        project_id=project_id,
        run_id=run_id,
        selected_patterns=state.get("selected_patterns", []),
        findings=state.get("research_findings", []),
        architecture=state["architecture"],
        tasks=tasks,
    )
    run = await RunRepository(session).get_by_project(project_id=project_id, run_id=run_id)
    if run is not None:
        run.output_json = {
            "selected_patterns": [p.model_dump() for p in state.get("selected_patterns", [])],
            "research_findings": [f.model_dump() for f in state.get("research_findings", [])],
            "architecture": state["architecture"].model_dump(),
            "tasks": [task.model_dump() for task in tasks],
            "critic_report": state["critic_report"].model_dump(),
            "artifact_paths": paths,
        }
    return {"artifact_paths": paths}


async def request_planning_approval_node(
    state: PlanningState,
    session: AsyncSession,
) -> PlanningState:
    run = await RunRepository(session).get_by_project(
        project_id=state["project_id"],
        run_id=state["run_id"],
    )
    if run is None:
        return {"errors": ["run not found"]}
    run.status = RunStatus.AWAITING_APPROVAL
    run.current_node = "planning_approval"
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


def critic_passed(state: PlanningState) -> str:
    report = state.get("critic_report")
    if report and report.passed:
        return "persist"
    return "revise" if state.get("critic_iteration", 0) < 3 else "persist"


async def _persist_finding(
    repo: ResearchLogRepository,
    project_id: str,
    run_id: str,
    finding: ResearchFinding,
) -> ResearchLog:
    return await repo.create_research_log(
        project_id=project_id,
        run_id=run_id,
        source_kind=ResearchSourceKind(finding.source_kind),
        source_id=finding.source_id,
        citation=finding.citation,
        claim=finding.claim,
        confidence=finding.confidence,
    )


def _all_requirements(requirements: dict) -> list[dict]:
    return list(requirements.get("functional_requirements", [])) + list(
        requirements.get("non_functional_requirements", []),
    )


def _requirement_ids(requirements: list[dict]) -> list[str]:
    return [requirement.get("id", "REQ") for requirement in requirements] or ["REQ-GENERAL"]
