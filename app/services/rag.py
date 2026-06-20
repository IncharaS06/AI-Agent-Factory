from app.services.vector_store import DocumentSearchResult, DocumentVectorStore


def retrieve_project_document_context(
    *,
    project_id: str,
    query: str,
    top_k: int = 8,
) -> list[DocumentSearchResult]:
    """Project-scoped RAG retrieval helper for future workflows."""
    return DocumentVectorStore().search_documents(project_id=project_id, query=query, top_k=top_k)
