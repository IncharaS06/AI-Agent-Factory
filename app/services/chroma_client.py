import logging
import math
from pathlib import Path
from typing import Any, Protocol

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)


class VectorCollection(Protocol):
    def upsert(
        self,
        *,
        ids: list[str],
        embeddings: list[list[float]],
        documents: list[str],
        metadatas: list[dict[str, Any]],
    ) -> None:
        ...

    def query(
        self,
        *,
        query_embeddings: list[list[float]],
        n_results: int,
        where: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        ...


class InMemoryVectorCollection:
    """Chroma-like in-memory collection for tests and missing local deps."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.rows: dict[str, dict[str, Any]] = {}

    def upsert(
        self,
        *,
        ids: list[str],
        embeddings: list[list[float]],
        documents: list[str],
        metadatas: list[dict[str, Any]],
    ) -> None:
        for row_id, embedding, document, metadata in zip(
            ids,
            embeddings,
            documents,
            metadatas,
            strict=True,
        ):
            self.rows[row_id] = {
                "id": row_id,
                "embedding": embedding,
                "document": document,
                "metadata": metadata,
            }

    def query(
        self,
        *,
        query_embeddings: list[list[float]],
        n_results: int,
        where: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        all_ids: list[list[str]] = []
        all_documents: list[list[str]] = []
        all_metadatas: list[list[dict[str, Any]]] = []
        all_distances: list[list[float]] = []

        for query_embedding in query_embeddings:
            candidates = [
                row
                for row in self.rows.values()
                if _metadata_matches(row["metadata"], where)
            ]
            scored = [
                (row, _cosine_distance(query_embedding, row["embedding"]))
                for row in candidates
            ]
            scored.sort(key=lambda item: item[1])
            top = scored[:n_results]
            all_ids.append([row["id"] for row, _distance in top])
            all_documents.append([row["document"] for row, _distance in top])
            all_metadatas.append([row["metadata"] for row, _distance in top])
            all_distances.append([distance for _row, distance in top])

        return {
            "ids": all_ids,
            "documents": all_documents,
            "metadatas": all_metadatas,
            "distances": all_distances,
        }


class InMemoryVectorClient:
    def __init__(self) -> None:
        self.collections: dict[str, InMemoryVectorCollection] = {}

    def get_or_create_collection(self, name: str) -> InMemoryVectorCollection:
        if name not in self.collections:
            self.collections[name] = InMemoryVectorCollection(name)
        return self.collections[name]


_IN_MEMORY_CLIENT = InMemoryVectorClient()


class ChromaClientProvider:
    """Provides ChromaDB persistent collections with a test-safe fallback."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.persist_dir = Path(self.settings.chroma_persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self._client: Any | None = None
        self._fallback = False

    def client(self) -> Any:
        if self._client is not None:
            return self._client
        try:
            import chromadb

            self._client = chromadb.PersistentClient(path=str(self.persist_dir))
        except Exception as exc:  # noqa: BLE001 - fallback keeps unit tests hermetic
            logger.warning(
                "chromadb_unavailable_using_in_memory_vector_client",
                extra={"error": exc.__class__.__name__},
            )
            self._client = _IN_MEMORY_CLIENT
            self._fallback = True
        return self._client

    def collection(self, name: str) -> VectorCollection:
        return self.client().get_or_create_collection(name=name)

    def ping(self) -> bool:
        self.collection("healthcheck")
        return self.persist_dir.exists()

    @property
    def using_fallback(self) -> bool:
        self.client()
        return self._fallback


def ping_chroma(settings: Settings | None = None) -> bool:
    return ChromaClientProvider(settings).ping()


def _metadata_matches(metadata: dict[str, Any], where: dict[str, Any] | None) -> bool:
    if not where:
        return True
    return all(metadata.get(key) == value for key, value in where.items())


def _cosine_distance(left: list[float], right: list[float]) -> float:
    dot = sum(a * b for a, b in zip(left, right, strict=False))
    left_norm = math.sqrt(sum(value * value for value in left)) or 1.0
    right_norm = math.sqrt(sum(value * value for value in right)) or 1.0
    similarity = dot / (left_norm * right_norm)
    return 1.0 - similarity
