from app.services.chroma_client import InMemoryVectorCollection
from app.services.embeddings import DeterministicHashEmbeddingService
from app.services.vector_store import DocumentChunkForIndex, DocumentVectorStore


def make_store() -> DocumentVectorStore:
    return DocumentVectorStore(
        collection=InMemoryVectorCollection("documents"),
        embedding_service=DeterministicHashEmbeddingService(dimensions=32),
    )


def test_document_vector_store_filters_by_project_id():
    store = make_store()
    store.upsert_chunks(
        project_id="project-a",
        chunks=[
            DocumentChunkForIndex(
                chunk_id="a-1",
                document_id="doc-a",
                section_id="doc-a-S0001",
                section_title="A",
                text="upload documents with fastapi",
                page=None,
                kind="BRD",
                ordinal=1,
            ),
        ],
    )
    store.upsert_chunks(
        project_id="project-b",
        chunks=[
            DocumentChunkForIndex(
                chunk_id="b-1",
                document_id="doc-b",
                section_id="doc-b-S0001",
                section_title="B",
                text="upload documents with fastapi",
                page=None,
                kind="BRD",
                ordinal=1,
            ),
        ],
    )

    results = store.search_documents(project_id="project-a", query="upload", top_k=10)

    assert len(results) == 1
    assert results[0].document_id == "doc-a"
    assert results[0].metadata["project_id"] == "project-a"


def test_document_vector_store_returns_ranked_results():
    store = make_store()
    inserted = store.upsert_chunks(
        project_id="project-a",
        chunks=[
            DocumentChunkForIndex(
                chunk_id="chunk-1",
                document_id="doc-1",
                section_id="doc-1-S0001",
                section_title="Requirements",
                text="authentication with jwt bearer token",
                page=1,
                kind="TRD",
                ordinal=1,
            ),
            DocumentChunkForIndex(
                chunk_id="chunk-2",
                document_id="doc-1",
                section_id="doc-1-S0002",
                section_title="Other",
                text="spreadsheet export formatting",
                page=2,
                kind="TRD",
                ordinal=2,
            ),
        ],
    )

    results = store.search_documents(project_id="project-a", query="jwt authentication", top_k=1)

    assert inserted == 2
    assert len(results) == 1
    assert results[0].chunk_id == "chunk-1"
    assert results[0].section_title == "Requirements"
