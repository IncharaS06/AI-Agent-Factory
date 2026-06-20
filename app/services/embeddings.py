import hashlib
import logging
import math
from typing import Protocol

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


class EmbeddingService(Protocol):
    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        ...

    def embed_query(self, text: str) -> list[float]:
        ...


class SentenceTransformerEmbeddingService:
    """Sentence Transformers embedding provider.

    The import is intentionally lazy so tests can run without downloading local
    model weights. In a real local setup, install `sentence-transformers` and set
    `EMBEDDING_MODEL` in `.env`.
    """

    def __init__(self, model_name: str) -> None:
        from sentence_transformers import SentenceTransformer

        self.model_name = model_name
        self.model = SentenceTransformer(model_name)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        vectors = self.model.encode(texts, normalize_embeddings=True)
        return vectors.tolist()

    def embed_query(self, text: str) -> list[float]:
        return self.embed_documents([text])[0]


class DeterministicHashEmbeddingService:
    """Small deterministic embedding fallback for hermetic tests/dev.

    This is not semantic embedding. It exists only so unit tests and local
    environments without model weights remain runnable. Production/dev with the
    declared stack should use `SentenceTransformerEmbeddingService`.
    """

    def __init__(self, dimensions: int = 64) -> None:
        self.dimensions = dimensions

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)

    def _embed(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        tokens = text.lower().split()
        for token in tokens or [text.lower()]:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % self.dimensions
            vector[index] += 1.0
        norm = math.sqrt(sum(value * value for value in vector)) or 1.0
        return [value / norm for value in vector]


def get_embedding_service(settings: Settings | None = None) -> EmbeddingService:
    settings = settings or get_settings()
    try:
        return SentenceTransformerEmbeddingService(settings.embedding_model)
    except Exception as exc:  # noqa: BLE001 - local fallback keeps tests hermetic
        logger.warning(
            "sentence_transformer_unavailable_using_hash_embeddings",
            extra={"error": exc.__class__.__name__},
        )
        return DeterministicHashEmbeddingService()
