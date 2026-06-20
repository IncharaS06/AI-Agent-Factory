from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import RunStatus, WorkflowName
from app.db.models import Run, Task
from app.schemas.traceability import (
    DocumentSectionRequirementLink,
    RequirementPatternLink,
    RequirementTaskLink,
    TaskGeneratedFileLink,
    TraceabilityResponse,
)


class TraceabilityService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def build_project_traceability(self, project_id: str) -> TraceabilityResponse:
        requirements_run = await self._latest_completed_run(project_id, WorkflowName.REQUIREMENTS)
        planning_run = await self._latest_completed_or_awaiting(project_id, WorkflowName.PLANNING)

        doc_to_req: list[DocumentSectionRequirementLink] = []
        req_to_pattern: list[RequirementPatternLink] = []
        req_to_task: list[RequirementTaskLink] = []
        task_to_file: list[TaskGeneratedFileLink] = []

        if requirements_run is not None:
            requirements = requirements_run.output_json.get("requirements", {})
            for requirement in _all_requirement_items(requirements):
                requirement_id = requirement.get("id", "")
                for section_id in requirement.get("source_section_ids", []):
                    document_id = section_id.split("-S", 1)[0] if "-S" in section_id else ""
                    doc_to_req.append(
                        DocumentSectionRequirementLink(
                            document_id=document_id,
                            section_id=section_id,
                            requirement_id=requirement_id,
                        ),
                    )

        if planning_run is not None:
            for pattern in planning_run.output_json.get("selected_patterns", []):
                for requirement_id in pattern.get("requirement_refs", []):
                    req_to_pattern.append(
                        RequirementPatternLink(
                            requirement_id=requirement_id,
                            pattern_name=pattern.get("name", ""),
                        ),
                    )

            tasks = await self._tasks_for_run(project_id=project_id, run_id=planning_run.id)
            for task in tasks:
                for requirement_id in task.requirement_refs_json:
                    req_to_task.append(
                        RequirementTaskLink(requirement_id=requirement_id, task_id=task.id),
                    )
                for file_path in task.generated_files_json:
                    task_to_file.append(TaskGeneratedFileLink(task_id=task.id, file_path=file_path))

        return TraceabilityResponse(
            project_id=project_id,
            document_sections_to_requirements=doc_to_req,
            requirements_to_patterns=req_to_pattern,
            requirements_to_tasks=req_to_task,
            tasks_to_files=task_to_file,
        )

    async def _latest_completed_run(
        self,
        project_id: str,
        workflow_name: WorkflowName,
    ) -> Run | None:
        result = await self.session.execute(
            select(Run)
            .where(
                Run.project_id == project_id,
                Run.workflow_name == workflow_name,
                Run.status == RunStatus.COMPLETED,
            )
            .order_by(Run.created_at.desc()),
        )
        return result.scalars().first()

    async def _latest_completed_or_awaiting(
        self,
        project_id: str,
        workflow_name: WorkflowName,
    ) -> Run | None:
        result = await self.session.execute(
            select(Run)
            .where(
                Run.project_id == project_id,
                Run.workflow_name == workflow_name,
                Run.status.in_([RunStatus.COMPLETED, RunStatus.AWAITING_APPROVAL]),
            )
            .order_by(Run.created_at.desc()),
        )
        return result.scalars().first()

    async def _tasks_for_run(self, *, project_id: str, run_id: str) -> list[Task]:
        result = await self.session.execute(
            select(Task)
            .where(Task.project_id == project_id, Task.run_id == run_id)
            .order_by(Task.ordinal.asc()),
        )
        return list(result.scalars().all())


def _all_requirement_items(requirements: dict) -> list[dict]:
    return list(requirements.get("functional_requirements", [])) + list(
        requirements.get("non_functional_requirements", []),
    )
