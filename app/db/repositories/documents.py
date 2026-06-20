from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.enums import DocumentStatus
from app.db.models import Document, DocumentChunk, DocumentSection
from app.db.repositories.base import BaseRepository


class DocumentRepository(BaseRepository[Document]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session=session, model=Document)

    async def get_by_project(self, *, project_id: str, document_id: str) -> Document | None:
        result = await self.session.execute(
            select(Document).where(Document.project_id == project_id, Document.id == document_id),
        )
        return result.scalar_one_or_none()

    async def get_by_hash(self, *, project_id: str, content_hash: str) -> Document | None:
        result = await self.session.execute(
            select(Document).where(
                Document.project_id == project_id,
                Document.content_hash == content_hash,
            ),
        )
        return result.scalar_one_or_none()

    async def create_document(
        self,
        *,
        document_id: str,
        project_id: str,
        filename: str,
        mime_type: str,
        kind: str,
        content_hash: str,
        storage_path: str,
    ) -> Document:
        document = Document(
            id=document_id,
            project_id=project_id,
            filename=filename,
            mime_type=mime_type,
            kind=kind,
            content_hash=content_hash,
            storage_path=storage_path,
            parse_status=DocumentStatus.PENDING,
        )
        self.session.add(document)
        await self.session.flush()
        return document


class DocumentSectionRepository(BaseRepository[DocumentSection]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session=session, model=DocumentSection)

    async def list_by_document(self, *, project_id: str, document_id: str) -> list[DocumentSection]:
        result = await self.session.execute(
            select(DocumentSection)
            .where(
                DocumentSection.project_id == project_id,
                DocumentSection.document_id == document_id,
            )
            .order_by(DocumentSection.ordinal),
        )
        return list(result.scalars().all())

    async def replace_sections(
        self,
        *,
        project_id: str,
        document_id: str,
        sections: list[DocumentSection],
    ) -> None:
        await self.session.execute(
            delete(DocumentSection).where(
                DocumentSection.project_id == project_id,
                DocumentSection.document_id == document_id,
            ),
        )
        self.session.add_all(sections)
        await self.session.flush()


class DocumentChunkRepository(BaseRepository[DocumentChunk]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session=session, model=DocumentChunk)

    async def replace_chunks(
        self,
        *,
        project_id: str,
        document_id: str,
        chunks: list[DocumentChunk],
    ) -> None:
        await self.session.execute(
            delete(DocumentChunk).where(
                DocumentChunk.project_id == project_id,
                DocumentChunk.document_id == document_id,
            ),
        )
        self.session.add_all(chunks)
        await self.session.flush()
