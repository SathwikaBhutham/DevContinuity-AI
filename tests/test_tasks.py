"""Unit tests for reading tasks from CSV."""

from uuid import uuid4

import pytest

from app.ingestion.tasks import TaskFileError, collect_tasks

HEADER = "task_id,description,assigned_to,priority,status,requirement_id,due_date\n"


@pytest.fixture
def collect(tmp_path):
    def run(content, encoding="utf-8"):
        path = tmp_path / "tasks.csv"
        path.write_bytes(content.encode(encoding))
        failures = {}
        records = list(
            collect_tasks(path, project_id="demo", run_id=uuid4(), failures=failures)
        )
        return records, failures

    return run


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig"])
def test_task_values_are_kept_exactly(collect, encoding):
    row = 'TASK-018,"Exclude cancelled orders, then test",dev_2,High,done,,2026-10-09\n'
    [record], failures = collect(HEADER + row, encoding)

    assert failures == {}
    assert record.key == ("demo", "task", "TASK-018")
    assert record.payload["row"]["description"] == "Exclude cancelled orders, then test"
    assert record.payload["row"]["requirement_id"] == ""


def test_bad_rows_are_reported_and_good_rows_kept(collect):
    records, failures = collect(
        HEADER
        + "TASK-1,First,dev_01,High,open,REQ-001,2026-10-01\n"
        + "TASK-2,Too,many,commas,dev_01,High,open,REQ-001,2026-10-01\n"
        + "TASK-3,Too few\n"
        + ",No id,dev_01,High,open,REQ-001,2026-10-01\n"
        + "TASK-1,Again,dev_01,High,open,REQ-001,2026-10-01\n"
    )

    assert [record.source_id for record in records] == ["TASK-1"]
    assert list(failures) == [f"tasks.csv line {n}" for n in (3, 4, 5, 6)]
    assert "Duplicate" in failures["tasks.csv line 6"]


def test_moving_a_row_does_not_change_its_hash(collect):
    one = "TASK-1,First,dev_01,High,open,REQ-001,2026-10-01\n"
    two = "TASK-2,Second,dev_01,High,open,REQ-001,2026-10-01\n"
    before, _ = collect(HEADER + one + two)
    after, _ = collect(HEADER + two + one)

    assert before[0].content_hash == after[1].content_hash


@pytest.mark.parametrize("content", ["", "task_id,status\nTASK-1,open\n"])
def test_missing_columns_stop_the_import(collect, content):
    with pytest.raises(TaskFileError, match="Missing columns"):
        collect(content)


def test_wrong_encoding_gives_a_clear_error(collect):
    with pytest.raises(TaskFileError, match="UTF-8"):
        collect(HEADER + "TASK-1,Caf\u00e9,d,High,open,,\n", encoding="cp1252")
