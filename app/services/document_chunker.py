from dataclasses import dataclass

from app.services.document_parser import ParsedSection


@dataclass(frozen=True)
class DocumentChunk:
    section_id: str
    chunk_id: str
    text: str
    ordinal: int


def build_section_id(document_id: str, ordinal: int) -> str:
    return f"{document_id}-S{ordinal:04d}"


def chunk_sections(
    document_id: str,
    sections: list[ParsedSection],
    *,
    max_chars: int = 2000,
    overlap_chars: int = 200,
) -> list[DocumentChunk]:
    chunks: list[DocumentChunk] = []

    for section in sections:
        section_id = build_section_id(document_id, section.ordinal)
        text = section.text.strip()
        if not text:
            continue

        start = 0
        section_chunk_number = 1
        while start < len(text):
            end = min(start + max_chars, len(text))
            chunk_text = text[start:end].strip()
            if chunk_text:
                chunks.append(
                    DocumentChunk(
                        section_id=section_id,
                        chunk_id=f"{section_id}-C{section_chunk_number:04d}",
                        text=chunk_text,
                        ordinal=len(chunks) + 1,
                    ),
                )
                section_chunk_number += 1

            if end >= len(text):
                break
            start = max(0, end - overlap_chars)

    return chunks
