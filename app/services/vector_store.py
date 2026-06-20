from dataclasses import dataclass
from typing import Any

from app.core.config import Settings
from app.services.chroma_client import ChromaClientProvider, VectorCollection
from app.services.embeddings import EmbeddingService, get_embedding_service

DOCUMENTS_COLLECTION = "documents"
PATTERNS_COLLECTION = "patterns"


@dataclass(frozen=True)
class DocumentChunkForIndex:
    chunk_id: str
    document_id: str
    section_id: str
    section_title: str
    text: str
    page: int | None
    kind: str
    ordinal: int


@dataclass(frozen=True)
class DocumentSearchResult:
    chunk_id: str
    document_id: str
    section_id: str
    section_title: str
    text: str
    score: float
    metadata: dict[str, Any]


class DocumentVectorStore:
    def __init__(
        self,
        *,
        collection: VectorCollection | None = None,
        embedding_service: EmbeddingService | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.collection = collection or ChromaClientProvider(settings).collection(
            DOCUMENTS_COLLECTION,
        )
        self.embedding_service = embedding_service or get_embedding_service(settings)

    def upsert_chunks(self, *, project_id: str, chunks: list[DocumentChunkForIndex]) -> int:
        if not chunks:
            return 0

        documents = [chunk.text for chunk in chunks]
        embeddings = self.embedding_service.embed_documents(documents)
        ids = [chunk.chunk_id for chunk in chunks]
        metadatas = [
            {
                "project_id": project_id,
                "document_id": chunk.document_id,
                "section_id": chunk.section_id,
                "section_title": chunk.section_title,
                "page": chunk.page if chunk.page is not None else -1,
                "kind": chunk.kind,
                "ordinal": chunk.ordinal,
            }
            for chunk in chunks
        ]
        self.collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )
        return len(chunks)

    def search_documents(
        self,
        *,
        project_id: str,
        query: str,
        top_k: int = 8,
    ) -> list[DocumentSearchResult]:
        query_embedding = self.embedding_service.embed_query(query)
        raw = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where={"project_id": project_id},
        )
        ids = raw.get("ids", [[]])[0]
        documents = raw.get("documents", [[]])[0]
        metadatas = raw.get("metadatas", [[]])[0]
        distances = raw.get("distances", [[]])[0]

        results: list[DocumentSearchResult] = []
        for chunk_id, text, metadata, distance in zip(
            ids,
            documents,
            metadatas,
            distances,
            strict=False,
        ):
            results.append(
                DocumentSearchResult(
                    chunk_id=chunk_id,
                    document_id=metadata["document_id"],
                    section_id=metadata["section_id"],
                    section_title=metadata.get("section_title", ""),
                    text=text,
                    score=1.0 - float(distance),
                    metadata=metadata,
                ),
            )
        return results


@dataclass(frozen=True)
class PatternForIndex:
    pattern_id: str
    name: str
    intent: str
    structure: str
    when_to_use: str
    tags: list[str]
    source: str


@dataclass(frozen=True)
class PatternSearchHit:
    pattern_id: str
    name: str
    score: float
    matched_fields: list[str]
    metadata: dict[str, Any]


class PatternVectorStore:
    def __init__(
        self,
        *,
        collection: VectorCollection | None = None,
        embedding_service: EmbeddingService | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.collection = collection or ChromaClientProvider(settings).collection(
            PATTERNS_COLLECTION,
        )
        self.embedding_service = embedding_service or get_embedding_service(settings)

    def upsert_patterns(self, patterns: list[PatternForIndex]) -> int:
        if not patterns:
            return 0
        documents = [self._index_text(pattern) for pattern in patterns]
        embeddings = self.embedding_service.embed_documents(documents)
        ids = [pattern.pattern_id for pattern in patterns]
        metadatas = [
            {
                "pattern_id": pattern.pattern_id,
                "name": pattern.name,
                "tags": ",".join(sorted(pattern.tags)),
                "source": pattern.source,
            }
            for pattern in patterns
        ]
        self.collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )
        return len(patterns)

    def search_patterns(
        self,
        *,
        query: str,
        top_k: int = 8,
        tags: list[str] | None = None,
    ) -> list[PatternSearchHit]:
        query_embedding = self.embedding_service.embed_query(query)
        raw = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=max(top_k * 3, top_k),
            where=None,
        )
        ids = raw.get("ids", [[]])[0]
        metadatas = raw.get("metadatas", [[]])[0]
        distances = raw.get("distances", [[]])[0]

        required_tags = set(tags or [])
        results: list[PatternSearchHit] = []
        for pattern_id, metadata, distance in zip(ids, metadatas, distances, strict=False):
            metadata_tags = {tag for tag in metadata.get("tags", "").split(",") if tag}
            if required_tags and not required_tags.issubset(metadata_tags):
                continue
            results.append(
                PatternSearchHit(
                    pattern_id=pattern_id,
                    name=metadata.get("name", ""),
                    score=1.0 - float(distance),
                    matched_fields=["intent", "when_to_use", "structure"],
                    metadata=metadata,
                ),
            )
            if len(results) >= top_k:
                break
        return results

    @staticmethod
    def _index_text(pattern: PatternForIndex) -> str:
        return "\n".join(
            [
                pattern.name,
                pattern.intent,
                pattern.when_to_use,
                pattern.structure,
                " ".join(pattern.tags),
            ],
        )
