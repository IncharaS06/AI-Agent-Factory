from dataclasses import dataclass
from pathlib import Path

from docx import Document as DocxDocument
from openpyxl import load_workbook
from pypdf import PdfReader

from app.core.errors import APIError


@dataclass(frozen=True)
class ParsedSection:
    title: str
    text: str
    page: int | None
    ordinal: int


def parse_document(path: Path, extension: str) -> list[ParsedSection]:
    extension = extension.lower().lstrip(".")
    if extension == "pdf":
        return parse_pdf(path)
    if extension == "docx":
        return parse_docx(path)
    if extension == "xlsx":
        return parse_xlsx(path)
    if extension in {"md", "txt"}:
        return parse_text_file(path, markdown=extension == "md")

    raise APIError(
        code="unsupported_document_type",
        message=f"Unsupported parser extension: {extension}",
        status_code=415,
    )


def parse_pdf(path: Path) -> list[ParsedSection]:
    reader = PdfReader(str(path))
    sections: list[ParsedSection] = []
    for index, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            sections.append(
                ParsedSection(
                    title=f"Page {index}",
                    text=text,
                    page=index,
                    ordinal=len(sections) + 1,
                ),
            )
    return sections or [ParsedSection(title="Document", text="", page=None, ordinal=1)]


def parse_docx(path: Path) -> list[ParsedSection]:
    document = DocxDocument(str(path))
    sections: list[ParsedSection] = []
    current_title = "Document"
    current_lines: list[str] = []

    def flush() -> None:
        nonlocal current_lines
        text = "\n".join(line for line in current_lines if line).strip()
        if text:
            sections.append(
                ParsedSection(
                    title=current_title,
                    text=text,
                    page=None,
                    ordinal=len(sections) + 1,
                ),
            )
        current_lines = []

    for paragraph in document.paragraphs:
        text = paragraph.text.strip()
        if not text:
            continue
        style_name = ""
        if paragraph.style and paragraph.style.name:
            style_name = paragraph.style.name.lower()
        if style_name.startswith("heading"):
            flush()
            current_title = text
        else:
            current_lines.append(text)

    flush()
    return sections or [ParsedSection(title="Document", text="", page=None, ordinal=1)]


def parse_xlsx(path: Path) -> list[ParsedSection]:
    workbook = load_workbook(filename=str(path), read_only=True, data_only=True)
    sections: list[ParsedSection] = []

    for sheet in workbook.worksheets:
        rows: list[str] = []
        for row in sheet.iter_rows(values_only=True):
            values = [
                str(value).strip()
                for value in row
                if value is not None and str(value).strip()
            ]
            if values:
                rows.append(" | ".join(values))
        text = "\n".join(rows).strip()
        if text:
            sections.append(
                ParsedSection(
                    title=sheet.title,
                    text=text,
                    page=None,
                    ordinal=len(sections) + 1,
                ),
            )

    workbook.close()
    return sections or [ParsedSection(title="Workbook", text="", page=None, ordinal=1)]


def parse_text_file(path: Path, *, markdown: bool) -> list[ParsedSection]:
    text = path.read_text(encoding="utf-8", errors="replace")
    if markdown:
        sections = parse_markdown_sections(text)
        if sections:
            return sections

    stripped = text.strip()
    return [ParsedSection(title="Document", text=stripped, page=None, ordinal=1)]


def parse_markdown_sections(text: str) -> list[ParsedSection]:
    sections: list[ParsedSection] = []
    current_title = "Document"
    current_lines: list[str] = []

    def flush() -> None:
        nonlocal current_lines
        body = "\n".join(current_lines).strip()
        if body:
            sections.append(
                ParsedSection(
                    title=current_title,
                    text=body,
                    page=None,
                    ordinal=len(sections) + 1,
                ),
            )
        current_lines = []

    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            title = stripped.lstrip("#").strip()
            if title:
                flush()
                current_title = title
                continue
        current_lines.append(line)

    flush()
    return sections
