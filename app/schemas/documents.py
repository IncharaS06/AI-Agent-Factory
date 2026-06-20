from pydantic import BaseModel

from app.db.enums import DocumentStatus


class DocumentResponse(BaseModel):
    id: str
    project_id: str
    filename: str
    mime_type: str
    kind: str
    content_hash: str
    storage_path: str
    parse_status: DocumentStatus
    section_count: int
    chunk_count: int
    error: str | None = None


class DocumentSectionResponse(BaseModel):
    id: str
    document_id: str
    section_id: str
    title: str
    page: int | None
    ordinal: int
    text_preview: str | None


class DocumentSectionsResponse(BaseModel):
    items: list[DocumentSectionResponse]
    total: int
