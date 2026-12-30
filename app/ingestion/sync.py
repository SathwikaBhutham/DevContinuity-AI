"""Synchronize one GitHub repository into the Bronze layer."""

import argparse
import logging
import os
from collections.abc import Callable, Iterable
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from pathlib import Path
from uuid import UUID, uuid4

from pydantic import BaseModel

from app.config import load_settings
from app.ingestion.bronze import BRONZE_ROOT, BronzeStore
from app.ingestion.github_client import GitHubClient
from app.ingestion.github_collector import GitHubCollector
from app.ingestion.records import RawRecord, SourceType

logger = logging.getLogger(__name__)

OVERLAP = timedelta(minutes=10)


class RunStatus(StrEnum):
    SUCCEEDED = "succeeded"
    PARTIAL = "partial"
    FAILED = "failed"


class StageResult(BaseModel):
    """Outcome of collecting one kind of data."""

    written: int = 0
    skipped: int = 0
    error: str | None = None


class SyncRun(BaseModel):
    """A permanent record of one synchronization."""

    run_id: UUID
    project_id: str
    repository: str
    status: RunStatus
    since: datetime | None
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

    def last_success(self, project_id: str, repository: str) -> datetime | None:
        """Return when the latest fully successful run started."""
        folder = self._root / project_id
        for path in sorted(folder.glob("*.json"), reverse=True):
            run = SyncRun.model_validate_json(path.read_text(encoding="utf-8"))
            if run.repository == repository and run.status is RunStatus.SUCCEEDED:
                return run.started_at
        return None


def sync_repository(
    client: GitHubClient,
    *,
    project_id: str,
    repository: str,
    store: BronzeStore,
    runs: RunLog,
) -> SyncRun:
    """Collect everything new from one repository and record the outcome."""
    run_id = uuid4()
    started_at = datetime.now(UTC)
    last_success = runs.last_success(project_id, repository)
    since = last_success - OVERLAP if last_success else None
    collector = GitHubCollector(
        client, project_id=project_id, repository=repository, run_id=run_id
    )

    def new_commits() -> Iterable[RawRecord]:
        known = store.versions(project_id, SourceType.COMMIT)
        return collector.commits(known)

    stages: dict[str, StageResult] = {}
    sources: dict[str, Callable[[], Iterable[RawRecord]]] = {
        "repository": lambda: [collector.repository()],
        "commits": new_commits,
        "issues_and_pull_requests": lambda: collector.issues_and_pull_requests(since),
    }
    for name, collect in sources.items():
        stages[name] = _run_stage(name, collect, store)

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


def _run_stage(
    name: str, collect: Callable[[], Iterable[RawRecord]], store: BronzeStore
) -> StageResult:
    """Run one stage. A failure is recorded and does not stop the others."""
    try:
        result = store.write(collect())
    except Exception as error:
        logger.exception("Stage %s failed", name)
        return StageResult(error=f"{type(error).__name__}: {error}")
    logger.info("Stage %s: %d new, %d unchanged", name, result.written, result.skipped)
    return StageResult(written=result.written, skipped=result.skipped)


def _overall_status(stages: dict[str, StageResult]) -> RunStatus:
    failures = sum(stage.error is not None for stage in stages.values())
    if failures == 0:
        return RunStatus.SUCCEEDED
    return RunStatus.FAILED if failures == len(stages) else RunStatus.PARTIAL


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, help="e.g. customer-analytics")
    parser.add_argument("--repository", required=True, help="owner/name")
    args = parser.parse_args()

    settings = load_settings()
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    with GitHubClient(settings.github_token) as client:
        run = sync_repository(
            client,
            project_id=args.project,
            repository=args.repository,
            store=BronzeStore(),
            runs=RunLog(),
        )
    return 0 if run.status is RunStatus.SUCCEEDED else 1


if __name__ == "__main__":
    raise SystemExit(main())
