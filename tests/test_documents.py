"""Unit tests for reading documents. Files are created on the fly."""

from uuid import uuid4

import docx
import pytest
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from app.ingestion import documents
from app.ingestion.documents import collect_documents


def make_pdf(path, *pages):
    """Create a PDF with one line of text per page."""
    writer = PdfWriter()
    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    for text in pages:
        page = writer.add_blank_page(width=300, height=300)
        content = DecodedStreamObject()
        content.set_data(f"BT /F1 12 Tf 20 200 Td ({text}) Tj ET".encode())
        page[NameObject("/Contents")] = content
        page[NameObject("/Resources")] = DictionaryObject(
            {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})}
        )
    writer.write(path)


@pytest.fixture
def collect(tmp_path):
    def run():
        failures = {}
        records = collect_documents(
            tmp_path, project_id="demo", run_id=uuid4(), failures=failures
        )
        return {record.source_id: record.payload for record in records}, failures

    return run


def test_pdf_text_keeps_its_page_number(tmp_path, collect):
    make_pdf(tmp_path / "spec.pdf", "Overview", "REQ-024 excludes cancelled orders")
    loaded, failures = collect()

    assert failures == {}
    assert loaded["spec.pdf"]["sections"] == [
        {"location": "page 1", "text": "Overview"},
        {"location": "page 2", "text": "REQ-024 excludes cancelled orders"},
    ]


def test_word_text_is_split_by_heading_and_includes_tables(tmp_path, collect):
    document = docx.Document()
    document.add_paragraph("Introduction")
    document.add_heading("Revenue rules", level=1)
    document.add_paragraph("Exclude cancelled orders.")
    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text, table.cell(0, 1).text = "REQ-024", "High"
    document.save(tmp_path / "rules.docx")
    loaded, _ = collect()

    first, second = loaded["rules.docx"]["sections"]
    assert first == {"location": "start", "text": "Introduction"}
    assert second["location"] == "Revenue rules"
    assert second["text"].endswith("Exclude cancelled orders.\nREQ-024 | High")


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "utf-16"])
def test_text_files_are_read_in_common_encodings(tmp_path, collect, encoding):
    folder = tmp_path / "decisions"
    folder.mkdir()
    text = "# TDR-001\nCaf\u00e9 orders"
    (folder / "TDR-001.md").write_bytes(text.encode(encoding))
    loaded, _ = collect()

    assert loaded["decisions/TDR-001.md"]["sections"][0]["text"] == text


def test_bad_files_are_reported_without_stopping_the_rest(tmp_path, collect):
    (tmp_path / "fake.pdf").write_text("not a pdf")
    (tmp_path / "broken.pdf").write_bytes(b"%PDF-1.7 damaged")
    (tmp_path / "fake.docx").write_text("not a zip")
    (tmp_path / "empty.txt").write_text("  \n")
    (tmp_path / "legacy.txt").write_bytes(b"Caf\xe9")
    make_pdf(tmp_path / "scan.pdf", "")
    (tmp_path / "good.txt").write_text("Meeting notes")
    (tmp_path / "ignored.exe").write_text("not a document")
    loaded, failures = collect()

    assert set(loaded) == {"good.txt"}
    assert set(failures) == {
        "fake.pdf", "broken.pdf", "fake.docx", "empty.txt", "legacy.txt", "scan.pdf"
    }


def test_oversized_file_is_rejected(tmp_path, collect, monkeypatch):
    monkeypatch.setattr(documents, "MAX_FILE_BYTES", 10)
    (tmp_path / "large.txt").write_text("more than ten bytes")
    loaded, failures = collect()

    assert loaded == {}
    assert "larger" in failures["large.txt"]
