from app.services.document_chunker import build_section_id, chunk_sections
from app.services.document_parser import ParsedSection


def test_build_section_id_is_stable():
    assert build_section_id("doc-1", 2) == "doc-1-S0002"


def test_chunk_sections_creates_overlapping_chunks():
    sections = [ParsedSection(title="Long", text="a" * 2500, page=None, ordinal=1)]

    chunks = chunk_sections("doc-1", sections, max_chars=1000, overlap_chars=100)

    assert len(chunks) == 3
    assert chunks[0].section_id == "doc-1-S0001"
    assert chunks[0].chunk_id == "doc-1-S0001-C0001"
    assert chunks[1].chunk_id == "doc-1-S0001-C0002"
