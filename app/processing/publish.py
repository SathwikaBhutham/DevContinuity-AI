"""Copy a project's Silver and Gold results into PostgreSQL."""

import argparse
import re
from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import asdict
from pathlib import Path
from typing import Any

from deltalake import DeltaTable
from sqlalchemy.orm import Session

from app.config import PROJECT_ROOT
from app.database import models
from app.database.connection import session_scope
from app.database.repositories.imports import Changes, ImportRepository
from app.database.repositories.runs import RunRepository
from app.processing.links import find_links
from app.processing.patterns import TEST_FILE

Row = dict[str, Any]
Transaction = Callable[[], AbstractContextManager[Session]]
DATA = PROJECT_ROOT / "data"


class Lake:
    """Read Delta tables directly, without starting Spark."""

    def __init__(self, project_id: str, root: Path = DATA) -> None:
        self._project_id = project_id
        self._root = root

    def rows(self, layer: str, name: str) -> list[Row]:
        table = DeltaTable(str(self._root / layer / name))
        only_project = [("project_id", "=", self._project_id)]
        data = table.to_pyarrow_table(filters=only_project, engine="datafusion")
        return data.to_pylist()


def pick(rows: list[Row], *names: str) -> list[Row]:
    """Keep only the named columns."""
    return [{name: row[name] for name in names} for row in rows]


def publish(
    project_id: str, name: str, lake: Lake | None = None
) -> dict[str, Changes]:
    """Save everything in one transaction, so readers never see half of it."""
    lake = lake or Lake(project_id)
    silver = {
        table: lake.rows("silver", table)
        for table in (
            "developers", "tasks", "requirements", "documents", "commits",
            "commit_files", "pull_requests", "pull_request_commits", "issues",
            "requirement_mentions",
        )
    }
    decisions = lake.rows("gold", "decisions")
    status = {row["requirement_id"]: row for row in lake.rows("gold", "requirements")}
    developers = {row["developer_id"] for row in silver["developers"]}

    requirements = [
        {
            **row,
            "evidence_status": status[row["requirement_id"]]["status"],
            "review_reasons": status[row["requirement_id"]]["review_reasons"],
            "last_code_at": status[row["requirement_id"]]["last_code_at"],
        }
        for row in silver["requirements"]
    ]
    for row in silver["tasks"]:
        if row["developer_id"] not in developers:
            row["developer_id"] = None
    for row in silver["commit_files"]:
        row["is_test"] = bool(re.search(TEST_FILE, row["file_path"]))
    documents = {row["file_path"]: row for row in silver["documents"]}

    # Order matters: a row must exist before another row can point to it.
    tables = {
        models.Developer: pick(
            silver["developers"], "developer_id", "name", "role", "emails",
            "joined_on", "left_on",
        ),
        models.Requirement: pick(
            requirements, "requirement_id", "title", "description",
            "acceptance_criteria", "priority", "owner", "created_on", "changed_on",
            "file_path", "evidence_status", "review_reasons", "last_code_at",
        ),
        models.Task: pick(
            silver["tasks"], "task_id", "description", "developer_id", "priority",
            "status", "due_on",
        ),
        models.Commit: pick(
            silver["commits"], "commit_id", "title", "description", "author_name",
            "developer_id", "authored_at", "is_merge", "additions", "deletions",
            "source_url",
        ),
        models.CommitFile: pick(
            silver["commit_files"], "commit_id", "file_path", "change_type",
            "additions", "deletions", "is_test",
        ),
        models.PullRequest: pick(
            silver["pull_requests"], "pull_request", "title", "description", "status",
            "branch", "created_at", "merged_at", "source_url",
        ),
        models.Issue: pick(
            silver["issues"], "issue", "title", "description", "status", "created_at",
            "closed_at", "source_url",
        ),
        models.Document: pick(
            list(documents.values()), "file_path", "format", "file_sha256",
            "source_updated_at",
        ),
        models.Decision: pick(
            decisions, "decision_id", "title", "problem", "decision", "reason",
            "alternative", "related_file", "file_path",
        ),
    }
    links = find_links(
        mentions=silver["requirement_mentions"],
        pull_requests=silver["pull_requests"],
        pull_request_commits=silver["pull_request_commits"],
        issues=silver["issues"],
        decisions=decisions,
    )

    results = {}
    with session_scope() as session:
        imports = ImportRepository(session, project_id)
        imports.save_project(name)
        for model, rows in tables.items():
            results[model.__tablename__] = imports.save_rows(model, rows)
        results["relationships"] = imports.save_links(links)
    return results


def publish_and_record(
    project_id: str, name: str, transaction: Transaction = session_scope
) -> dict[str, Changes]:
    """Publish, and keep a record of the run even if it fails."""
    # Separate transactions: undoing a failed load must not undo its record.
    with transaction() as session:
        run_id = RunRepository(session).start(project_id)
    try:
        results = publish(project_id, name)
    except BaseException as error:
        reason = (str(error).splitlines() or ["no message"])[0][:500]
        with transaction() as session:
            RunRepository(session).fail(run_id, f"{type(error).__name__}: {reason}")
        raise
    changes = {table: asdict(change) for table, change in results.items()}
    with transaction() as session:
        RunRepository(session).succeed(run_id, changes)
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True)
    parser.add_argument("--name", required=True, help='e.g. "Customer Analytics"')
    args = parser.parse_args()
    for table, changes in publish_and_record(args.project, args.name).items():
        print(
            f"{table:<15} {changes.added:>4} added  {changes.updated:>4} updated"
            f"  {changes.removed:>4} removed"
        )


if __name__ == "__main__":
    main()
