"""Unit tests for the Silver cleaning rules. These need PySpark."""

from datetime import date, datetime

import pytest

pytest.importorskip("pyspark")

from app.processing.cleaning import (
    TASK_PAYLOAD,
    clean_developers,
    clean_tasks,
    split_valid,
)


def clean(spark, **changes):
    """Clean one task and return its valid and quarantined rows."""
    row = {
        "task_id": "TASK-1", "description": " Load orders\n", "assigned_to": "dev_01",
        "priority": "High", "status": "done", "requirement_id": "REQ-011",
        "due_date": "2026-10-09",
    }
    record = ("demo", "TASK-1", datetime(2026, 12, 30), ("tasks.csv", row | changes))
    schema = (
        "project_id STRING, source_id STRING, ingested_at TIMESTAMP, "
        f"payload {TASK_PAYLOAD}"
    )
    cleaned = clean_tasks(spark.createDataFrame([record], schema))
    valid, rejected = split_valid(cleaned, "task", "task_id")
    return valid.collect(), rejected.collect()


@pytest.mark.parametrize(
    ("written", "expected"),
    [
        ("Done", "done"),
        ("completed", "done"),
        ("In Progress", "in_progress"),
        ("in-progress", "in_progress"),
        (" open ", "open"),
    ],
)
def test_status_spellings_are_unified(spark, written, expected):
    [task], _ = clean(spark, status=written)

    assert task.status == expected


def test_values_are_trimmed_and_typed(spark):
    [task], rejected = clean(spark, requirement_id="req-011")

    assert rejected == []
    assert task.description == "Load orders"
    assert task.priority == "high"
    assert task.requirement_id == "REQ-011"
    assert task.due_on == date(2026, 10, 9)


def test_blank_optional_values_become_null(spark):
    [task], _ = clean(spark, assigned_to=" ", requirement_id="", due_date="")

    assert (task.developer_id, task.requirement_id, task.due_on) == (None, None, None)


def test_every_problem_is_reported_with_the_original(spark):
    valid, [row] = clean(
        spark, status="maybe", priority="", due_date="soon", requirement_id="24"
    )

    assert valid == []
    assert row.problems == [
        "Unknown status: maybe",
        "Unknown priority: (empty)",
        "Invalid due date: soon",
        "Invalid requirement ID: 24",
    ]
    assert '"status":"maybe"' in row.original


def test_developer_keeps_every_email_in_lower_case(spark):
    rows = spark.createDataFrame(
        [("dev_02", "Arjun Mehta", "A@x.com; b@x.com", "Engineer", "2026-09-07", None)],
        "developer_id STRING, name STRING, emails STRING, role STRING, "
        "joined STRING, `left` STRING",
    )
    [developer] = clean_developers(rows, "demo").collect()

    assert developer.emails == ["a@x.com", "b@x.com"]
    assert developer.joined_on == date(2026, 9, 7)
    assert developer.left_on is None
