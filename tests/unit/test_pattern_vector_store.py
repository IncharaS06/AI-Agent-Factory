from app.services.chroma_client import InMemoryVectorCollection
from app.services.embeddings import DeterministicHashEmbeddingService
from app.services.vector_store import PatternForIndex, PatternVectorStore


def test_pattern_vector_store_filters_by_tags():
    store = PatternVectorStore(
        collection=InMemoryVectorCollection("patterns"),
        embedding_service=DeterministicHashEmbeddingService(dimensions=32),
    )
    store.upsert_patterns(
        [
            PatternForIndex(
                pattern_id="rag",
                name="RAG",
                intent="Ground answers in retrieved documents.",
                structure="retrieve then synthesize",
                when_to_use="Use for citations.",
                tags=["retrieval", "citations"],
                source="test",
            ),
            PatternForIndex(
                pattern_id="router",
                name="Router",
                intent="Dispatch requests to branches.",
                structure="route then execute",
                when_to_use="Use for complexity routing.",
                tags=["routing"],
                source="test",
            ),
        ],
    )

    results = store.search_patterns(query="documents citations", tags=["retrieval"], top_k=10)

    assert len(results) == 1
    assert results[0].pattern_id == "rag"
