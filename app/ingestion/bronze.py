"""Append-only storage for raw records (the Bronze layer)."""

import hashlib
import os
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from itertools import batched
from pathlib import Path

from app.config import PROJECT_ROOT
from app.ingestion.records import RawRecord, SourceType

BRONZE_ROOT = PROJECT_ROOT / "data" / "bronze"


@dataclass(frozen=True)
class WriteResult:
    """How many records were saved, and how many were already stored."""

    written: int
    skipped: int


class BronzeStore:
    """Save raw records as JSON Lines files that are never edited."""

    def __init__(self, root: Path = BRONZE_ROOT) -> None:
        self._root = root

    def versions(self, project_id: str, source_type: SourceType) -> dict[str, str]:
        """Return the latest content hash of every stored source item."""
        latest: dict[str, str] = {}
        folder = self._folder(project_id, source_type)
        for path in sorted(folder.glob("*.jsonl")):
            with path.open(encoding="utf-8") as file:
                for line in file:
                    record = RawRecord.model_validate_json(line)
                    latest[record.source_id] = record.content_hash
        return latest

    def write(self, records: Iterable[RawRecord], batch_size: int = 100) -> WriteResult:
        """Save new records and new versions, skipping unchanged ones."""
        written = skipped = 0
        stored: dict[tuple[str, SourceType], dict[str, str]] = {}
        for batch in batched(records, batch_size):
            pending = defaultdict(list)
            for record in batch:
                group = (record.project_id, record.source_type)
                if group not in stored:
                    stored[group] = self.versions(*group)
                if stored[group].get(record.source_id) == record.content_hash:
                    skipped += 1
                    continue
                stored[group][record.source_id] = record.content_hash
                pending[group].append(record)
            for group, new_records in pending.items():
                self._save(self._folder(*group), new_records)
                written += len(new_records)
        return WriteResult(written, skipped)

    def _folder(self, project_id: str, source_type: SourceType) -> Path:
        return self._root / source_type.value / project_id

    def _save(self, folder: Path, records: list[RawRecord]) -> None:
        """Write one file completely, or not at all."""
        folder.mkdir(parents=True, exist_ok=True)
        first = records[0]
        name = f"{first.ingested_at:%Y%m%dT%H%M%S%fZ}_{first.run_id}"
        temporary = folder / f"{name}.tmp"
        try:
            with temporary.open("x", encoding="utf-8", newline="\n") as file:
                for record in records:
                    file.write(record.model_dump_json() + "\n")
                file.flush()
                os.fsync(file.fileno())
            os.replace(temporary, folder / f"{name}.jsonl")
        finally:
            temporary.unlink(missing_ok=True)

    def save_original(self, source: Path, project_id: str, sha256: str) -> None:
        """Keep one untouched copy of a document, named by its fingerprint."""
        folder = self._root / "_originals" / project_id
        target = folder / f"{sha256}{source.suffix.lower()}"
        if target.exists():
            return
        data = source.read_bytes()
        if hashlib.sha256(data).hexdigest() != sha256:
            raise OSError(f"{source.name} changed while it was being read.")
        folder.mkdir(parents=True, exist_ok=True)
        temporary = target.with_suffix(".tmp")
        temporary.write_bytes(data)
        os.replace(temporary, target)
