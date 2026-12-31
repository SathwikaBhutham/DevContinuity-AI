"""Unit tests for the Silver quality checks."""

import pytest

pytest.importorskip("pyspark")

from app.processing.quality import run_checks

COLUMNS = {
    "silver_developers": "developer_id STRING, emails ARRAY<STRING>",
    "silver_tasks": "task_id STRING, developer_id STRING",
    "silver_requirements": "requirement_id STRING",
    "silver_documents": "file_path STRING, section_number INT",
    "silver_commits": "commit_id STRING, developer_id STRING, author_name STRING",
    "silver_commit_files": "commit_id STRING, file_path STRING",
    "silver_pull_requests": "pull_request INT",
    "silver_pull_request_commits": "pull_request INT, commit_id STRING",
    "silver_issues": "issue INT",
    "silver_quarantine": "source_type STRING, source_id STRING",
    "silver_requirement_mentions": "requirement_id STRING, source_type STRING, "
    "source_id STRING, is_known BOOLEAN",
    "bronze_task": "source_id STRING",
    "bronze_document": "source_id STRING",
    "bronze_github_commit": "source_id STRING",
    "bronze_github_pull_request": "source_id STRING",
    "bronze_github_issue": "source_id STRING",
}
HEALTHY = {
    "silver_developers": [("dev_01", ["a@x.com"]), ("dev_02", ["b@x.com"])],
    "silver_tasks": [("TASK-1", "dev_01"), ("TASK-2", None)],
    "bronze_task": [("TASK-1",), ("TASK-2",)],
    "silver_commits": [("c1", "dev_01", "Maya")],
    "bronze_github_commit": [("c1",)],
    "silver_commit_files": [("c1", "a.py"), ("c1", "b.py")],
    "silver_issues": [(7,)],
    "bronze_github_issue": [("7",)],
}


@pytest.fixture
def failures(spark):
    """Run the checks on healthy tables with some of them replaced."""

    def run(**changes):
        for name, schema in COLUMNS.items():
            rows = (HEALTHY | changes).get(name, [])
            spark.createDataFrame(rows, schema).createOrReplaceTempView(name)
        found = run_checks(spark, "demo").filter("failures > 0").collect()
        return {row.check_name: (row.severity, row.examples) for row in found}

    return run


def test_healthy_tables_pass_every_check(failures):
    assert failures() == {}


def test_repeated_and_missing_keys_are_errors(failures):
    found = failures(silver_issues=[(7,), (7,), (None,)])

    assert found == {
        "issues: key is unique and present": ("error", ["(empty)", "7"])
    }


def test_lost_row_is_an_error_unless_quarantined(failures):
    bronze = [("TASK-1",), ("TASK-2",), ("TASK-3",)]
    lost = failures(bronze_task=bronze)
    kept = failures(bronze_task=bronze, silver_quarantine=[("task", "TASK-3")])

    assert lost == {"tasks: nothing lost from Bronze": ("error", ["TASK-3"])}
    assert kept == {"quarantine: is empty": ("warning", ["task TASK-3"])}


def test_shared_email_and_missing_commit_are_errors(failures):
    found = failures(
        silver_developers=[("dev_01", ["a@x.com"]), ("dev_02", ["a@x.com"])],
        silver_commit_files=[("c9", "a.py")],
    )

    assert found == {
        "developers: an email belongs to one person": ("error", ["a@x.com"]),
        "commit_files: commit exists": ("error", ["c9"]),
    }


def test_unknown_people_and_requirements_are_warnings(failures):
    found = failures(
        silver_tasks=[("TASK-1", "dev_99"), ("TASK-2", None)],
        silver_commits=[("c1", None, "Someone")],
        silver_requirement_mentions=[("REQ-242", "issue", "7", False)],
    )

    assert found == {
        "tasks: developer is known": ("warning", ["TASK-1"]),
        "commits: author is known": ("warning", ["c1 Someone"]),
        "mentions: requirement exists": ("warning", ["REQ-242 in issue 7"]),
    }
