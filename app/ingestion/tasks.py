"""Read development tasks from CSV as standard raw records."""

import csv
import logging
from collections.abc import Iterator
from pathlib import Path
from uuid import UUID

from app.ingestion.records import RawRecord, SourceType

logger = logging.getLogger(__name__)

REQUIRED_COLUMNS = frozenset(
    {
        "task_id",
        "description",
        "assigned_to",
        "priority",
        "status",
        "requirement_id",
        "due_date",
    }
)


class TaskFileError(ValueError):
    """The whole file cannot be used."""


def collect_tasks(
    path: Path, *, project_id: str, run_id: UUID, failures: dict[str, str]
) -> Iterator[RawRecord]:
    """Read one record per task, recording rows that cannot be used."""
    seen: set[str] = set()
    try:
        with path.open(encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file, strict=True)
            _check_columns(reader.fieldnames)
            for row in reader:
                task_id = (row["task_id"] or "").strip()
                problem = _find_problem(row, task_id, seen)
                if problem:
                    place = f"{path.name} line {reader.line_num}"
                    logger.warning("Skipped %s: %s", place, problem)
                    failures[place] = problem
                    continue
                seen.add(task_id)
                yield RawRecord.create(
                    project_id=project_id,
                    source_type=SourceType.TASK,
                    source_id=task_id,
                    run_id=run_id,
                    payload={"file_name": path.name, "row": row},
                )
    except (csv.Error, UnicodeDecodeError) as error:
        raise TaskFileError(f"{path.name} is not a valid UTF-8 CSV file.") from error


def _check_columns(columns: list[str] | None) -> None:
    names = columns or []
    missing = REQUIRED_COLUMNS - set(names)
    if missing:
        raise TaskFileError(f"Missing columns: {', '.join(sorted(missing))}.")
    if len(names) != len(set(names)):
        raise TaskFileError("Two columns have the same name.")


def _find_problem(row: dict, task_id: str, seen: set[str]) -> str | None:
    if None in row or None in row.values():
        return "Wrong number of values. Check for an unquoted comma."
    if not task_id:
        return "The task_id is empty."
    if task_id in seen:
        return f"Duplicate task_id {task_id}."
    return None
