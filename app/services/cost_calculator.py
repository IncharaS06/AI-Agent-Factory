from dataclasses import dataclass

from app.core.config import Settings, get_settings


@dataclass(frozen=True)
class ModelPricing:
    input_per_1k: float = 0.0
    output_per_1k: float = 0.0


class CostCalculator:
    """Token cost calculator.

    With Ollama/local models the default cost is zero. The shape mirrors paid LLM
    accounting so the same `usage` table can support OpenAI later.
    """

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def calculate(
        self,
        *,
        model: str | None,
        tokens_in: int,
        tokens_out: int,
    ) -> float:
        _ = model
        if self.settings.run_cost_limit_usd == 0:
            return 0.0
        pricing = ModelPricing()
        return (tokens_in / 1000 * pricing.input_per_1k) + (
            tokens_out / 1000 * pricing.output_per_1k
        )
