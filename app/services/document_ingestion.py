import json
import logging
from pathlib import Path

from app.db.enums import DocumentStatus
from app.db.models import DocumentChunk as DocumentChunkModel
from app.db.models import DocumentSection
from app.db.repositories.documents import (
    DocumentChunkRepository,
    DocumentRepository,
    DocumentSectionRepository,
)
from app.db.session import get_sessionmaker
from app.services.document_chunker import build_section_id, chunk_sections
from app.services.document_parser import ParsedSection, parse_document
from app.services.filestore import FileStore
from app.services.vector_store import DocumentChunkForIndex, DocumentVectorStore
from app.utils.mime_types import normalize_extension

logger = logging.getLogger(__name__)


def _section_to_json(document_id: str, section: ParsedSection) -> dict[str, object]:
    return {
        "section_id": build_section_id(document_id, section.ordinal),
        "title": section.title,
        "text": section.text,
        "page": section.page,
        "ordinal": section.ordinal,
    }


async def parse_and_persist_document(project_id: str, document_id: str) -> None:
    """Background parse job for uploaded documents."""
    async_session = get_sessionmaker()
    store = FileStore()

    async with async_session() as session:
        document = await DocumentRepository(session).get_by_project(
            project_id=project_id,
            document_id=document_id,
        )
        if document is None:
            logger.warning("document_parse_skipped_missing_document")
            return

        try:
            document.parse_status = DocumentStatus.PARSING
            await session.commit()

            source_path = store.project_path(project_id, document.storage_path)
            extension = normalize_extension(document.filename, document.mime_type).lstrip(".")
            parsed_sections = parse_document(Path(source_path), extension)
            parsed_sections = _normalize_empty_sections(parsed_sections)
            parsed_chunks = chunk_sections(document_id, parsed_sections)

            section_models = [
                DocumentSection(
                    project_id=project_id,
                    document_id=document_id,
                    section_id=build_section_id(document_id, section.ordinal),
                    title=section.title,
                    page=section.page,
                    ordinal=section.ordinal,
                    text_preview=section.text[:500],
                )
                for section in parsed_sections
            ]
            chunk_models = [
                DocumentChunkModel(
                    project_id=project_id,
                    document_id=document_id,
                    section_id=chunk.section_id,
                    chunk_id=chunk.chunk_id,
                    ordinal=chunk.ordinal,
                    text=chunk.text,
                )
                for chunk in parsed_chunks
            ]

            await DocumentSectionRepository(session).replace_sections(
                project_id=project_id,
                document_id=document_id,
                sections=section_models,
            )
            await DocumentChunkRepository(session).replace_chunks(
                project_id=project_id,
                document_id=document_id,
                chunks=chunk_models,
            )

            document.section_count = len(section_models)
            document.chunk_count = len(chunk_models)
            document.parse_status = DocumentStatus.READY
            document.error = None

            _write_parse_artifacts(
                store=store,
                project_id=project_id,
                document_id=document_id,
                sections=parsed_sections,
                chunks=parsed_chunks,
            )
            _index_chunks(
                project_id=project_id,
                document_id=document_id,
                kind=document.kind,
                sections=parsed_sections,
                chunks=parsed_chunks,
            )
            await session.commit()
        except Exception as exc:  # noqa: BLE001 - background job must mark failure cleanly
            logger.exception("document_parse_failed")
            document.parse_status = DocumentStatus.FAILED
            document.error = str(exc)
            await session.commit()


def _normalize_empty_sections(sections: list[ParsedSection]) -> list[ParsedSection]:
    normalized = [section for section in sections if section.text.strip()]
    if normalized:
        return normalized
    return [ParsedSection(title="Document", text="", page=None, ordinal=1)]


def _index_chunks(
    *,
    project_id: str,
    document_id: str,
    kind: str,
    sections: list[ParsedSection],
    chunks,
) -> None:
    section_by_id = {
        build_section_id(document_id, section.ordinal): section
        for section in sections
    }
    chunks_for_index = []
    for chunk in chunks:
        section = section_by_id[chunk.section_id]
        chunks_for_index.append(
            DocumentChunkForIndex(
                chunk_id=chunk.chunk_id,
                document_id=document_id,
                section_id=chunk.section_id,
                section_title=section.title,
                text=chunk.text,
                page=section.page,
                kind=kind,
                ordinal=chunk.ordinal,
            ),
        )
    DocumentVectorStore().upsert_chunks(project_id=project_id, chunks=chunks_for_index)


def _write_parse_artifacts(
    *,
    store: FileStore,
    project_id: str,
    document_id: str,
    sections: list[ParsedSection],
    chunks,
) -> None:
    sections_payload = [_section_to_json(document_id, section) for section in sections]
    chunks_payload = [
        {
            "chunk_id": chunk.chunk_id,
            "section_id": chunk.section_id,
            "text": chunk.text,
            "ordinal": chunk.ordinal,
        }
        for chunk in chunks
    ]
    parsed_payload = {
        "document_id": document_id,
        "sections": sections_payload,
        "chunks": chunks_payload,
    }

    store.write_text(
        store.document_artifact_path(project_id, document_id, "sections.json"),
        json.dumps(sections_payload, indent=2),
    )
    store.write_text(
        store.document_artifact_path(project_id, document_id, "chunks.json"),
        json.dumps(chunks_payload, indent=2),
    )
    store.write_text(
        store.document_artifact_path(project_id, document_id, "parsed.json"),
        json.dumps(parsed_payload, indent=2),
    )
