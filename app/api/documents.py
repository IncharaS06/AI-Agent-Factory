from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, File, Form, Response, UploadFile

from app.api.deps import CurrentUser, DbSession
from app.api.projects import get_owned_project_or_404
from app.core.config import get_settings
from app.core.errors import APIError
from app.db.base import new_id
from app.db.models import Document, DocumentSection
from app.db.repositories.documents import DocumentRepository, DocumentSectionRepository
from app.schemas.documents import (
    DocumentResponse,
    DocumentSectionResponse,
    DocumentSectionsResponse,
)
from app.services.document_ingestion import parse_and_persist_document
from app.services.filestore import FileStore
from app.utils.hashing import sha256_bytes
from app.utils.mime_types import validate_document_type

router = APIRouter(prefix="/projects/{project_id}/documents", tags=["documents"])


def to_document_response(document: Document) -> DocumentResponse:
    return DocumentResponse(
        id=document.id,
        project_id=document.project_id,
        filename=document.filename,
        mime_type=document.mime_type,
        kind=document.kind,
        content_hash=document.content_hash,
        storage_path=document.storage_path,
        parse_status=document.parse_status,
        section_count=document.section_count,
        chunk_count=document.chunk_count,
        error=document.error,
    )


def to_section_response(section: DocumentSection) -> DocumentSectionResponse:
    return DocumentSectionResponse(
        id=section.id,
        document_id=section.document_id,
        section_id=section.section_id,
        title=section.title,
        page=section.page,
        ordinal=section.ordinal,
        text_preview=section.text_preview,
    )


@router.post("", response_model=DocumentResponse, status_code=202)
async def upload_document(
    project_id: str,
    background_tasks: BackgroundTasks,
    response: Response,
    session: DbSession,
    current_user: CurrentUser,
    file: Annotated[UploadFile, File()],
    kind: Annotated[str, Form()] = "other",
) -> DocumentResponse:
    await get_owned_project_or_404(
        session=session,
        current_user=current_user,
        project_id=project_id,
    )

    content = await file.read()
    max_bytes = get_settings().max_upload_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise APIError(
            code="file_too_large",
            message="Uploaded file exceeds the configured size limit",
            status_code=413,
            details={"max_upload_mb": get_settings().max_upload_mb},
        )

    filename = file.filename or "upload"
    content_type = file.content_type or "application/octet-stream"
    extension = validate_document_type(filename, content_type)
    content_hash = sha256_bytes(content)

    repo = DocumentRepository(session)
    existing_document = await repo.get_by_hash(project_id=project_id, content_hash=content_hash)
    if existing_document is not None:
        response.status_code = 200
        return to_document_response(existing_document)

    document_id = new_id()
    store = FileStore()
    store.ensure_project_dirs(project_id)
    upload_path = store.upload_path(project_id, document_id, extension)
    store.write_bytes(upload_path, content)
    storage_path = store.project_relative_path(project_id, upload_path)

    document = await repo.create_document(
        document_id=document_id,
        project_id=project_id,
        filename=filename,
        mime_type=content_type,
        kind=kind,
        content_hash=content_hash,
        storage_path=storage_path,
    )
    await session.commit()

    background_tasks.add_task(parse_and_persist_document, project_id, document_id)
    response.status_code = 202
    return to_document_response(document)


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    project_id: str,
    document_id: str,
    session: DbSession,
    current_user: CurrentUser,
) -> DocumentResponse:
    await get_owned_project_or_404(
        session=session,
        current_user=current_user,
        project_id=project_id,
    )
    document = await DocumentRepository(session).get_by_project(
        project_id=project_id,
        document_id=document_id,
    )
    if document is None:
        raise APIError(code="document_not_found", message="Document not found", status_code=404)
    return to_document_response(document)


@router.get("/{document_id}/sections", response_model=DocumentSectionsResponse)
async def get_document_sections(
    project_id: str,
    document_id: str,
    session: DbSession,
    current_user: CurrentUser,
) -> DocumentSectionsResponse:
    await get_document(
        project_id=project_id,
        document_id=document_id,
        session=session,
        current_user=current_user,
    )
    sections = await DocumentSectionRepository(session).list_by_document(
        project_id=project_id,
        document_id=document_id,
    )
    return DocumentSectionsResponse(
        items=[to_section_response(section) for section in sections],
        total=len(sections),
    )
