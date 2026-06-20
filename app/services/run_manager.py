from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import APIError
from app.db.enums import RunStatus, WorkflowName
from app.db.models import Run
from app.db.repositories.runs import RunRepository
from app.services.idempotency import normalize_idempotency_key
from app.services.run_locks import project_lock
from app.services.sse_bus import emit_run_event


def run_to_urls(project_id: str, run_id: str, workflow_name: WorkflowName) -> dict[str, str]:
    return {
        "run_url": f"/projects/{project_id}/runs/{run_id}",
        "events_url": f"/projects/{project_id}/runs/{run_id}/events",
        "hitl_ws_url": f"/projects/{project_id}/runs/{run_id}/hitl",
        "workflow_url": f"/projects/{project_id}/workflows/{workflow_name.value}",
    }


class RunManager:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = RunRepository(session)

    async def create_run(
        self,
        *,
        project_id: str,
        workflow_name: WorkflowName,
        input_json: dict,
        idempotency_key: str | None,
    ) -> Run:
        idempotency_key = normalize_idempotency_key(idempotency_key)
        async with project_lock(project_id):
            if idempotency_key is not None:
                existing = await self.repo.get_by_idempotency_key(
                    project_id=project_id,
                    idempotency_key=idempotency_key,
                )
                if existing is not None:
                    return existing

            active_run = await self.repo.get_active_for_project(project_id)
            if active_run is not None:
                raise APIError(
                    code="active_run_exists",
                    message="A workflow run is already active for this project",
                    status_code=409,
                    details={"run_id": active_run.id, "status": active_run.status.value},
                )

            run = await self.repo.create_run(
                project_id=project_id,
                workflow_name=workflow_name,
                input_json=input_json,
                idempotency_key=idempotency_key,
            )
            await emit_run_event(
                session=self.session,
                project_id=project_id,
                run_id=run.id,
                event_type="run_created",
                payload={"workflow_name": workflow_name.value, "status": run.status.value},
            )
            await self.session.commit()
            return run

    async def resume_run(self, run: Run) -> Run:
        if run.status not in {RunStatus.FAILED, RunStatus.PAUSED, RunStatus.AWAITING_APPROVAL}:
            raise APIError(
                code="run_not_resumable",
                message="Run is not in a resumable status",
                status_code=409,
                details={"status": run.status.value},
            )
        run.status = RunStatus.QUEUED
        run.last_error = None
        await emit_run_event(
            session=self.session,
            project_id=run.project_id,
            run_id=run.id,
            event_type="run_resumed",
            payload={"status": run.status.value},
        )
        await self.session.commit()
        return run
