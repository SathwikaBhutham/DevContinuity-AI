"""Unit tests for the sync command. No network access is needed."""

import pytest

from app.ingestion import sync
from app.ingestion.bronze import BronzeStore
from app.ingestion.github_client import GitHubError
from app.ingestion.records import RawRecord, SourceType
from app.ingestion.sync import OVERLAP, RunLog, RunStatus, sync_repository


@pytest.fixture
def run_sync(tmp_path, monkeypatch):
    """Run a sync against a scripted collector and temporary storage."""
    failing = set()
    seen = {"since": [], "known": []}

    class FakeCollector:
        def __init__(self, client, *, project_id, repository, run_id):
            self.common = {"project_id": project_id, "run_id": run_id}

        def make(self, source_type, source_id):
            if source_type in failing:
                raise GitHubError("GitHub is unavailable")
            return RawRecord.create(
                source_type=source_type,
                source_id=source_id,
                payload={"id": source_id},
                **self.common,
            )

        def repository(self):
            return self.make(SourceType.REPOSITORY, "1")

        def commits(self, known):
            seen["known"].append(set(known))
            if "aaa" not in known:
                yield self.make(SourceType.COMMIT, "aaa")

        def issues_and_pull_requests(self, since):
            seen["since"].append(since)
            yield self.make(SourceType.ISSUE, "7")

    monkeypatch.setattr(sync, "GitHubCollector", FakeCollector)

    def run(repository="demo/repo", fail=()):
        failing.clear()
        failing.update(fail)
        return sync_repository(
            None,
            project_id="demo",
            repository=repository,
            store=BronzeStore(tmp_path),
            runs=RunLog(tmp_path),
        )

    run.seen = seen
    return run


def test_second_sync_only_asks_for_changes(run_sync):
    first = run_sync()
    second = run_sync()

    assert first.status is second.status is RunStatus.SUCCEEDED
    assert run_sync.seen["since"] == [None, first.started_at - OVERLAP]
    assert run_sync.seen["known"] == [set(), {"aaa"}]
    assert sum(stage.written for stage in first.stages.values()) == 3
    assert sum(stage.written for stage in second.stages.values()) == 0


def test_partial_run_is_reported_and_does_not_move_the_cursor(run_sync):
    first = run_sync()
    second = run_sync(fail={SourceType.ISSUE})
    run_sync()

    assert second.status is RunStatus.PARTIAL
    assert "GitHub is unavailable" in second.stages["issues_and_pull_requests"].error
    assert run_sync.seen["since"][-1] == first.started_at - OVERLAP


def test_run_fails_when_every_stage_fails(run_sync):
    everything = {SourceType.REPOSITORY, SourceType.COMMIT, SourceType.ISSUE}

    assert run_sync(fail=everything).status is RunStatus.FAILED


def test_each_repository_has_its_own_cursor(run_sync):
    run_sync(repository="demo/one")
    run_sync(repository="demo/two")

    assert run_sync.seen["since"] == [None, None]
