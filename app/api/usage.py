from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.api.runs import get_run_or_404
from app.db.models import UsageRecord
from app.db.repositories.usage import UsageRepository
from app.schemas.usage import UsageNodeSummary, UsageRecordResponse, UsageResponse

router = APIRouter(prefix="/projects/{project_id}/runs/{run_id}/usage", tags=["usage"])


def to_usage_record_response(record: UsageRecord) -> UsageRecordResponse:
    return UsageRecordResponse(
        id=record.id,
        project_id=record.project_id,
        run_id=record.run_id,
        node=record.node,
        tool=record.tool,
        model=record.model,
        tokens_in=record.tokens_in,
        tokens_out=record.tokens_out,
        total_tokens=record.total_tokens,
        cost_usd=record.cost_usd,
        latency_ms=record.latency_ms,
    )


@router.get("", response_model=UsageResponse)
async def get_run_usage(
    project_id: str,
    run_id: str,
    session: DbSession,
    current_user: CurrentUser,
) -> UsageResponse:
    await get_run_or_404(
        project_id=project_id,
        run_id=run_id,
        session=session,
        current_user=current_user,
    )
    records = await UsageRepository(session).list_by_run(project_id=project_id, run_id=run_id)
    by_node_map: dict[str, dict[str, float | int]] = {}
    for record in records:
        summary = by_node_map.setdefault(
            record.node,
            {"tokens_in": 0, "tokens_out": 0, "total_tokens": 0, "cost_usd": 0.0, "call_count": 0},
        )
        summary["tokens_in"] += record.tokens_in
        summary["tokens_out"] += record.tokens_out
        summary["total_tokens"] += record.total_tokens
        summary["cost_usd"] += record.cost_usd
        summary["call_count"] += 1

    by_node = [
        UsageNodeSummary(
            node=node,
            tokens_in=int(values["tokens_in"]),
            tokens_out=int(values["tokens_out"]),
            total_tokens=int(values["total_tokens"]),
            cost_usd=float(values["cost_usd"]),
            call_count=int(values["call_count"]),
        )
        for node, values in sorted(by_node_map.items())
    ]
    return UsageResponse(
        project_id=project_id,
        run_id=run_id,
        total_tokens=sum(record.total_tokens for record in records),
        total_cost_usd=sum(record.cost_usd for record in records),
        by_node=by_node,
        records=[to_usage_record_response(record) for record in records],
    )
