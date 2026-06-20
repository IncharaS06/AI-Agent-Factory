from pathlib import Path

from docx import Document as DocxDocument
from openpyxl import Workbook

from app.services.document_parser import parse_document


def test_parse_markdown_sections(tmp_path: Path):
    path = tmp_path / "sample.md"
    path.write_text(
        "# Goals\nBuild the system.\n# Requirements\nUpload documents.",
        encoding="utf-8",
    )

    sections = parse_document(path, "md")

    assert [section.title for section in sections] == ["Goals", "Requirements"]
    assert sections[0].text == "Build the system."


def test_parse_txt_as_single_section(tmp_path: Path):
    path = tmp_path / "sample.txt"
    path.write_text("Plain requirements", encoding="utf-8")

    sections = parse_document(path, "txt")

    assert len(sections) == 1
    assert sections[0].title == "Document"
    assert sections[0].text == "Plain requirements"


def test_parse_docx_heading_sections(tmp_path: Path):
    path = tmp_path / "sample.docx"
    document = DocxDocument()
    document.add_heading("Goals", level=1)
    document.add_paragraph("Build the system.")
    document.add_heading("Requirements", level=1)
    document.add_paragraph("Upload documents.")
    document.save(path)

    sections = parse_document(path, "docx")

    assert [section.title for section in sections] == ["Goals", "Requirements"]


def test_parse_xlsx_sheets(tmp_path: Path):
    path = tmp_path / "sample.xlsx"
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "BRD"
    sheet.append(["Requirement", "Description"])
    sheet.append(["REQ-1", "Upload documents"])
    workbook.save(path)

    sections = parse_document(path, "xlsx")

    assert len(sections) == 1
    assert sections[0].title == "BRD"
    assert "REQ-1 | Upload documents" in sections[0].text
