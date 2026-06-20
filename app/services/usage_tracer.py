from contextvars import ContextVar
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.repositories.usage import UsageRepository
from app.services.cost_calculator import CostCalculator
from app.services.token_estimator import estimate_tokens


@dataclass
class UsageSnapshot:
    model: str | None = None
    tool: str | None = None
    tokens_in: int = 0
    tokens_out: int = 0
    cost_usd: float = 0.0


_current_usage: ContextVar[UsageSnapshot | None] = ContextVar("current_usage", default=None)


class TokenTracer:
    """Native local token/cost tracing seam.

    LLM wrappers can call `record_llm_call`. Node hooks call `flush_to_db` once
    the node completes.
    """

    def start(self) -> None:
        _current_usage.set(UsageSnapshot())

    def snapshot(self) -> UsageSnapshot:
        usage = _current_usage.get()
        if usage is None:
            usage = UsageSnapshot()
            _current_usage.set(usage)
        return usage

    def record_llm_call(
        self,
        *,
        prompt: str,
        completion: str,
        model: str | None,
        tool: str | None = None,
    ) -> UsageSnapshot:
        usage = self.snapshot()
        usage.model = model or usage.model
        usage.tool = tool or usage.tool
        usage.tokens_in += estimate_tokens(prompt)
        usage.tokens_out += estimate_tokens(completion)
        usage.cost_usd += CostCalculator().calculate(
            model=model,
            tokens_in=estimate_tokens(prompt),
            tokens_out=estimate_tokens(completion),
        )
        return usage

    async def flush_to_db(
        self,
        *,
        session: AsyncSession,
        project_id: str,
        run_id: str,
        node: str,
        latency_ms: float | None = None,
    ) -> UsageSnapshot:
        usage = self.snapshot()
        await UsageRepository(session).create_usage(
            project_id=project_id,
            run_id=run_id,
            node=node,
            tool=usage.tool,
            model=usage.model,
            tokens_in=usage.tokens_in,
            tokens_out=usage.tokens_out,
            cost_usd=usage.cost_usd,
            latency_ms=latency_ms,
        )
        return usage


usage_tracer = TokenTracer()
