"""Read project documents as standard raw records."""

import hashlib
import io
import logging
import zipfile
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

import docx
from docx.table import Table
from pypdf import PdfReader

from app.ingestion.records import RawRecord, SourceType

logger = logging.getLogger(__name__)

MAX_FILE_BYTES = 20 * 1024 * 1024
MAX_UNZIPPED_BYTES = 200 * 1024 * 1024

Sections = list[dict[str, str]]


class DocumentError(ValueError):
    """The file cannot be read as a supported document."""


def _read_pdf(data: bytes) -> Sections:
    if not data.startswith(b"%PDF-"):
        raise DocumentError("The content is not a PDF.")
    reader = PdfReader(io.BytesIO(data))
    if reader.is_encrypted:
        raise DocumentError("The PDF is password-protected.")
    return [
        {"location": f"page {number}", "text": page.extract_text()}
        for number, page in enumerate(reader.pages, start=1)
    ]


def _read_docx(data: bytes) -> Sections:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            unzipped = sum(entry.file_size for entry in archive.infolist())
    except zipfile.BadZipFile as error:
        raise DocumentError("The content is not a Word document.") from error
    if unzipped > MAX_UNZIPPED_BYTES:
        raise DocumentError("The document is too large when unpacked.")

    sections: Sections = []
    heading, lines = "start", []
    for block in docx.Document(io.BytesIO(data)).iter_inner_content():
        if isinstance(block, Table):
            for row in block.rows:
                lines.append(" | ".join(cell.text.strip() for cell in row.cells))
        elif block.style and block.style.name.startswith("Heading"):
            sections.append({"location": heading, "text": "\n".join(lines)})
            heading, lines = block.text.strip(), [block.text]
        else:
            lines.append(block.text)
    sections.append({"location": heading, "text": "\n".join(lines)})
    return sections


def _read_text(data: bytes) -> Sections:
    is_utf16 = data.startswith((b"\xff\xfe", b"\xfe\xff"))
    try:
        text = data.decode("utf-16" if is_utf16 else "utf-8-sig")
    except UnicodeDecodeError as error:
        raise DocumentError("Unknown text encoding. Save it as UTF-8.") from error
    return [{"location": "full text", "text": text}]


READERS: dict[str, Callable[[bytes], Sections]] = {
    ".pdf": _read_pdf,
    ".docx": _read_docx,
    ".md": _read_text,
    ".txt": _read_text,
}


def load_document(
    path: Path, *, root: Path, project_id: str, run_id: UUID
) -> RawRecord:
    """Check and read one document."""
    details = path.stat()
    if details.st_size > MAX_FILE_BYTES:
        raise DocumentError("The file is larger than 20 MB.")
    data = path.read_bytes()
    suffix = path.suffix.lower()
    try:
        sections = READERS[suffix](data)
    except DocumentError:
        raise
    except Exception as error:
        raise DocumentError(f"Unreadable file ({type(error).__name__}).") from error

    sections = [
        {**section, "text": section["text"].encode("utf-8", "replace").decode()}
        for section in sections
        if section["text"].strip()
    ]
    if not sections:
        raise DocumentError("No text found. It may be empty or a scanned image.")

    relative_path = path.relative_to(root).as_posix()
    return RawRecord.create(
        project_id=project_id,
        source_type=SourceType.DOCUMENT,
        source_id=relative_path,
        source_updated_at=datetime.fromtimestamp(details.st_mtime, UTC),
        run_id=run_id,
        payload={
            "file_path": relative_path,
            "format": suffix.removeprefix("."),
            "size_bytes": len(data),
            "file_sha256": hashlib.sha256(data).hexdigest(),
            "sections": sections,
        },
    )


def collect_documents(
    root: Path, *, project_id: str, run_id: UUID, failures: dict[str, str]
) -> Iterator[RawRecord]:
    """Read every supported document in a folder, recording failures."""
    root = root.resolve(strict=True)
    for path in sorted(root.rglob("*")):
        supported = path.suffix.lower() in READERS
        if not path.is_file() or not supported or path.name.startswith("~$"):
            continue
        name = path.relative_to(root).as_posix()
        if not path.resolve().is_relative_to(root):
            failures[name] = "The file links outside the document folder."
            continue
        try:
            yield load_document(
                path, root=root, project_id=project_id, run_id=run_id
            )
        except (DocumentError, OSError) as error:
            logger.warning("Skipped %s: %s", name, error)
            failures[name] = str(error)
