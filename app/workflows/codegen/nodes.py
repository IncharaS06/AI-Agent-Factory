from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import HITLRequestType, RunStatus, TaskStatus, WorkflowName
from app.db.models import Run
from app.db.repositories.artifacts import ArtifactRepository
from app.db.repositories.hitl_requests import HITLRequestRepository
from app.db.repositories.runs import RunRepository
from app.db.repositories.tasks import TaskRepository
from app.services.sse_bus import emit_run_event
from app.workflows.codegen.artifact_writer import write_generated_files
from app.workflows.codegen.bundle_builder import build_bundle
from app.workflows.codegen.developer import develop_task
from app.workflows.codegen.reviewers import review_generated_files
from app.workflows.codegen.state import CodegenState


async def load_approved_plan_node(state: CodegenState, session: AsyncSession) -> CodegenState:
    result = await session.execute(
        select(Run)
        .where(
            Run.project_id == state["project_id"],
            Run.workflow_name == WorkflowName.PLANNING,
            Run.status == RunStatus.COMPLETED,
        )
        .order_by(Run.created_at.desc()),
    )
    planning_run = result.scalars().first()
    if planning_run is None:
        return {"errors": ["No approved planning run found."]}

    tasks = await TaskRepository(session).list_by_run(
        project_id=state["project_id"],
        run_id=planning_run.id,
    )
    if not tasks:
        return {"errors": ["Approved planning run has no tasks."]}
    return {
        "planning_run_id": planning_run.id,
        "task_ids": [task.id for task in tasks],
        "current_task_index": 0,
    }


async def execute_tasks_node(state: CodegenState, session: AsyncSession) -> CodegenState:
    planning_run_id = state["planning_run_id"]
    project_id = state["project_id"]
    run_id = state["run_id"]
    tasks = await TaskRepository(session).list_by_run(project_id=project_id, run_id=planning_run_id)
    files_by_task: dict[str, list[str]] = {}
    task_results = []
    reviewer_reports = []

    for task in tasks:
        task.status = TaskStatus.IN_PROGRESS
        result = develop_task(task)
        reports = review_generated_files(result.files)
        result.passed_review = all(report.passed for report in reports)
        result.reviewer_feedback = [finding for report in reports for finding in report.findings]
        written = write_generated_files(project_id=project_id, run_id=run_id, files=result.files)
        files_by_task[task.id] = written
        task.generated_files_json = written
        task.status = TaskStatus.COMPLETED if result.passed_review else TaskStatus.FAILED
        task_results.append(result)
        reviewer_reports.extend(reports)
        await emit_run_event(
            session=session,
            project_id=project_id,
            run_id=run_id,
            event_type="task_completed" if result.passed_review else "task_failed",
            payload={"task_id": task.id, "files": written},
        )

    return {
        "task_results": task_results,
        "reviewer_reports": reviewer_reports,
        "artifact_paths": {"files_by_task": files_by_task},
    }


async def bundle_node(state: CodegenState, session: AsyncSession) -> CodegenState:
    files_by_task = state.get("artifact_paths", {}).get("files_by_task", {})
    bundle = build_bundle(
        project_id=state["project_id"],
        run_id=state["run_id"],
        planning_run_id=state["planning_run_id"],
        files_by_task=files_by_task,
    )
    await ArtifactRepository(session).create_artifact(
        project_id=state["project_id"],
        run_id=state["run_id"],
        artifact_type="bundle",
        storage_path=str(bundle["bundle_path"]),
        mime_type="application/zip",
        size_bytes=int(bundle["size_bytes"]),
    )
    run = await RunRepository(session).get_by_project(
        project_id=state["project_id"],
        run_id=state["run_id"],
    )
    if run is not None:
        run.output_json = {
            "planning_run_id": state["planning_run_id"],
            "task_results": [result.model_dump() for result in state.get("task_results", [])],
            "reviewer_reports": [
                report.model_dump() for report in state.get("reviewer_reports", [])
            ],
            "bundle_path": bundle["bundle_path"],
            "manifest_path": bundle["manifest_path"],
        }
    return {
        "bundle_path": str(bundle["bundle_path"]),
        "manifest_path": str(bundle["manifest_path"]),
    }


async def final_approval_node(state: CodegenState, session: AsyncSession) -> CodegenState:
    run = await RunRepository(session).get_by_project(
        project_id=state["project_id"],
        run_id=state["run_id"],
    )
    if run is None:
        return {"errors": ["run not found"]}
    run.status = RunStatus.AWAITING_APPROVAL
    run.current_node = "final_bundle_approval"
    await HITLRequestRepository(session).create_request(
        project_id=run.project_id,
        run_id=run.id,
        request_id=f"approval-{run.id}",
        request_type=HITLRequestType.APPROVAL,
        payload={"artifact": {"bundle_path": state.get("bundle_path")}},
        checkpoint_id=run.checkpoint_thread_id,
    )
    await emit_run_event(
        session=session,
        project_id=run.project_id,
        run_id=run.id,
        event_type="approval_requested",
        payload={"request_id": f"approval-{run.id}", "bundle_path": state.get("bundle_path")},
    )
    return {"approved": False}
