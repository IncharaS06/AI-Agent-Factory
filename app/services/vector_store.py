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
