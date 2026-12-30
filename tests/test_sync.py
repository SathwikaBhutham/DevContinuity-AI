"""Unit tests for the sync command. No network access is needed."""

import pytest

from app.ingestion import sync
from app.ingestion.bronze import BronzeStore
from app.ingestion.github_client import GitHubError
from app.ingestion.records import RawRecord, SourceType
from app.ingestion.sync import ISSUES, OVERLAP, RunLog, RunStatus, sync_project

HEADER = "task_id,description,assigned_to,priority,status,requirement_id,due_date\n"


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

    def run(repository="demo/repo", fail=(), **sources):
        failing.clear()
        failing.update(fail)
        return sync_project(
            project_id="demo",
            store=BronzeStore(tmp_path / "bronze"),
            runs=RunLog(tmp_path / "bronze"),
            client=object(),
            repository=repository,
            **sources,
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


def test_failed_issues_are_requested_again_next_time(run_sync):
    first = run_sync()
    second = run_sync(fail={SourceType.ISSUE})
    run_sync()

    assert second.status is RunStatus.PARTIAL
    assert "GitHub is unavailable" in second.stages[ISSUES].error
    assert run_sync.seen["since"][-1] == first.started_at - OVERLAP


def test_run_fails_when_every_stage_fails(run_sync):
    everything = {SourceType.REPOSITORY, SourceType.COMMIT, SourceType.ISSUE}

    assert run_sync(fail=everything).status is RunStatus.FAILED


def test_each_repository_has_its_own_cursor(run_sync):
    run_sync(repository="demo/one")
    run_sync(repository="demo/two")

    assert run_sync.seen["since"] == [None, None]


def test_documents_and_tasks_are_saved_with_originals(run_sync, tmp_path):
    folder = tmp_path / "documents"
    folder.mkdir()
    (folder / "notes.txt").write_bytes(b"Meeting notes")
    tasks = tmp_path / "tasks.csv"
    tasks.write_text(HEADER + "TASK-1,First,dev_01,High,open,,2026-10-01\n")
    run = run_sync(repository=None, documents=folder, tasks=tasks)

    assert run.status is RunStatus.SUCCEEDED
    assert {name: stage.written for name, stage in run.stages.items()} == {
        "documents": 1,
        "tasks": 1,
    }
    [original] = (tmp_path / "bronze" / "_originals" / "demo").iterdir()
    assert original.read_bytes() == b"Meeting notes"


def test_rejected_file_is_reported_without_blocking_issues(run_sync, tmp_path):
    folder = tmp_path / "documents"
    folder.mkdir()
    (folder / "fake.pdf").write_text("not a pdf")
    first = run_sync(documents=folder)
    run_sync(documents=folder)

    assert first.status is RunStatus.PARTIAL
    assert list(first.stages["documents"].rejected) == ["fake.pdf"]
    assert run_sync.seen["since"][-1] == first.started_at - OVERLAP


def test_sync_needs_at_least_one_source(run_sync):
    with pytest.raises(ValueError, match="at least one source"):
        run_sync(repository=None)
