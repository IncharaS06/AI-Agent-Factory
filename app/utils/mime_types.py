from pathlib import Path

from app.core.errors import APIError

SUPPORTED_DOCUMENT_EXTENSIONS = {".pdf", ".docx", ".xlsx", ".md", ".txt"}

SUPPORTED_DOCUMENT_MIME_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "text/markdown",
    "text/x-markdown",
    "text/plain",
}

EXTENSION_BY_MIME_TYPE = {
    "application/pdf": ".pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx",
    "text/markdown": ".md",
    "text/x-markdown": ".md",
    "text/plain": ".txt",
}


def normalize_extension(filename: str, content_type: str | None = None) -> str:
    extension = Path(filename).suffix.lower()
    if extension in SUPPORTED_DOCUMENT_EXTENSIONS:
        return extension

    if content_type in EXTENSION_BY_MIME_TYPE:
        return EXTENSION_BY_MIME_TYPE[content_type]

    raise APIError(
        code="unsupported_document_type",
        message="Unsupported document type",
        status_code=415,
        details={
            "filename": filename,
            "content_type": content_type,
            "supported_extensions": sorted(SUPPORTED_DOCUMENT_EXTENSIONS),
        },
    )


def validate_document_type(filename: str, content_type: str | None) -> str:
    extension = normalize_extension(filename, content_type)

    if content_type and content_type not in SUPPORTED_DOCUMENT_MIME_TYPES:
        if extension not in SUPPORTED_DOCUMENT_EXTENSIONS:
            raise APIError(
                code="unsupported_document_type",
                message="Unsupported document type",
                status_code=415,
                details={"filename": filename, "content_type": content_type},
            )

    return extension
