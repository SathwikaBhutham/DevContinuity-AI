"""Synchronize a project's sources into the Bronze layer."""

import argparse
import logging
import os
from collections.abc import Callable, Iterable, Iterator
from contextlib import nullcontext
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from pathlib import Path
from uuid import UUID, uuid4

from pydantic import BaseModel

from app.config import load_settings
from app.ingestion.bronze import BRONZE_ROOT, BronzeStore
from app.ingestion.documents import collect_documents
from app.ingestion.github_client import GitHubClient
from app.ingestion.github_collector import GitHubCollector
from app.ingestion.records import RawRecord, SourceType
from app.ingestion.tasks import collect_tasks

logger = logging.getLogger(__name__)

OVERLAP = timedelta(minutes=10)
ISSUES = "issues_and_pull_requests"

Failures = dict[str, str]
Collect = Callable[[Failures], Iterable[RawRecord]]


class RunStatus(StrEnum):
    SUCCEEDED = "succeeded"
    PARTIAL = "partial"
    FAILED = "failed"


class StageResult(BaseModel):
    """Outcome of collecting one kind of data."""

    written: int = 0
    skipped: int = 0
    rejected: Failures = {}
    error: str | None = None


class SyncRun(BaseModel):
    """A permanent record of one synchronization."""

    run_id: UUID
    project_id: str
    repository: str | None = None
    status: RunStatus
    since: datetime | None = None
    started_at: datetime
    finished_at: datetime
    stages: dict[str, StageResult]


class RunLog:
    """Save one small JSON file per run."""

    def __init__(self, root: Path = BRONZE_ROOT) -> None:
        self._root = root / "_runs"

    def save(self, run: SyncRun) -> None:
        folder = self._root / run.project_id
        folder.mkdir(parents=True, exist_ok=True)
        name = f"{run.started_at:%Y%m%dT%H%M%S%fZ}_{run.run_id}"
        temporary = folder / f"{name}.tmp"
        temporary.write_text(run.model_dump_json(indent=2), encoding="utf-8")
        os.replace(temporary, folder / f"{name}.json")

    def last_issue_sync(self, project_id: str, repository: str) -> datetime | None:
        """Return when the latest run that collected all issues started."""
        folder = self._root / project_id
        for path in sorted(folder.glob("*.json"), reverse=True):
            run = SyncRun.model_validate_json(path.read_text(encoding="utf-8"))
            stage = run.stages.get(ISSUES)
            if run.repository == repository and stage and stage.error is None:
                return run.started_at
        return None


def sync_project(
    *,
    project_id: str,
    store: BronzeStore,
    runs: RunLog,
    client: GitHubClient | None = None,
    repository: str | None = None,
    documents: Path | None = None,
    tasks: Path | None = None,
) -> SyncRun:
    """Collect everything new from the given sources and record the outcome."""
    run_id = uuid4()
    started_at = datetime.now(UTC)
    since = None
    sources: dict[str, Collect] = {}

    if client and repository:
        last_sync = runs.last_issue_sync(project_id, repository)
        since = last_sync - OVERLAP if last_sync else None
        github = GitHubCollector(
            client, project_id=project_id, repository=repository, run_id=run_id
        )
        sources["repository"] = lambda _: [github.repository()]
        sources["commits"] = lambda _: github.commits(
            store.versions(project_id, SourceType.COMMIT)
        )
        sources[ISSUES] = lambda _: github.issues_and_pull_requests(since)

    if documents:

        def read_documents(failures: Failures) -> Iterator[RawRecord]:
            for record in collect_documents(
                documents, project_id=project_id, run_id=run_id, failures=failures
            ):
                store.save_original(
                    documents / record.source_id,
                    project_id,
                    record.payload["file_sha256"],
                )
                yield record

        sources["documents"] = read_documents

    if tasks:
        sources["tasks"] = lambda failures: collect_tasks(
            tasks, project_id=project_id, run_id=run_id, failures=failures
        )

    if not sources:
        raise ValueError("Give at least one source to synchronize.")

    stages = {
        name: _run_stage(name, collect, store) for name, collect in sources.items()
    }
    run = SyncRun(
        run_id=run_id,
        project_id=project_id,
        repository=repository,
        status=_overall_status(stages),
        since=since,
        started_at=started_at,
        finished_at=datetime.now(UTC),
        stages=stages,
    )
    runs.save(run)
    logger.info("Sync %s: %s", run.run_id, run.status)
    return run


def _run_stage(name: str, collect: Collect, store: BronzeStore) -> StageResult:
    """Run one stage. A failure is recorded and does not stop the others."""
    rejected: Failures = {}
    try:
        result = store.write(collect(rejected))
    except Exception as error:
        logger.exception("Stage %s failed", name)
        return StageResult(rejected=rejected, error=f"{type(error).__name__}: {error}")
    logger.info(
        "Stage %s: %d new, %d unchanged, %d rejected",
        name, result.written, result.skipped, len(rejected),
    )
    return StageResult(
        written=result.written, skipped=result.skipped, rejected=rejected
    )


def _overall_status(stages: dict[str, StageResult]) -> RunStatus:
    if all(stage.error for stage in stages.values()):
        return RunStatus.FAILED
    if any(stage.error or stage.rejected for stage in stages.values()):
        return RunStatus.PARTIAL
    return RunStatus.SUCCEEDED


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, help="e.g. customer-analytics")
    parser.add_argument("--repository", help="owner/name")
    parser.add_argument("--documents", type=Path, help="folder of documents")
    parser.add_argument("--tasks", type=Path, help="CSV file of tasks")
    args = parser.parse_args()
    if not (args.repository or args.documents or args.tasks):
        parser.error("give --repository, --documents or --tasks")

    settings = load_settings()
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    github = GitHubClient(settings.github_token) if args.repository else nullcontext()
    with github as client:
        run = sync_project(
            project_id=args.project,
            store=BronzeStore(),
            runs=RunLog(),
            client=client,
            repository=args.repository,
            documents=args.documents,
            tasks=args.tasks,
        )
    return 0 if run.status is RunStatus.SUCCEEDED else 1


if __name__ == "__main__":
    raise SystemExit(main())
