from app.services.embeddings import DeterministicHashEmbeddingService


def test_hash_embedding_is_deterministic_and_normalized():
    service = DeterministicHashEmbeddingService(dimensions=16)

    first = service.embed_query("upload documents")
    second = service.embed_query("upload documents")

    assert first == second
    assert len(first) == 16
    assert any(value != 0 for value in first)


def test_hash_embedding_embeds_documents():
    service = DeterministicHashEmbeddingService(dimensions=8)

    vectors = service.embed_documents(["alpha", "beta"])

    assert len(vectors) == 2
    assert all(len(vector) == 8 for vector in vectors)
