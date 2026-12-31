"""Unit tests for the Gold queries."""

from datetime import date, datetime

import pytest

pytest.importorskip("pyspark")

from app.processing.gold import DECISIONS, KNOWLEDGE_GAPS, REQUIREMENTS

COLUMNS = {
    "silver_requirements": "requirement_id STRING, title STRING, priority STRING, "
    "owner STRING, changed_on DATE",
    "silver_tasks": "task_id STRING, status STRING, requirement_id STRING, "
    "description STRING, developer_id STRING",
    "silver_pull_requests": "pull_request INT, status STRING, title STRING",
    "silver_pull_request_commits": "pull_request INT, authored_at TIMESTAMP, "
    "developer_id STRING",
    "silver_commits": "commit_id STRING, authored_at TIMESTAMP, is_merge BOOLEAN",
    "silver_requirement_mentions": "requirement_id STRING, source_type STRING, "
    "source_id STRING, place STRING",
}
WORKED = datetime(2026, 11, 4, 12)
MERGED = {
    "silver_pull_requests": [(8, "merged", "Fix")],
    "silver_pull_request_commits": [(8, WORKED, "dev_02")],
}
IN_PULL = ("REQ-1", "pull_request", "8", "description")
IN_TEST = ("REQ-1", "test_file", "tests/test_a.py", "commit c1")


def task(status):
    return {"silver_tasks": [("TASK-1", status, "REQ-1", "Do it", "dev_02")]}


@pytest.fixture
def requirement(spark):
    """Return the Gold row for REQ-1 built from small Silver tables."""

    def run(changed_on=None, mentions=(), **tables):
        tables["silver_requirements"] = [("REQ-1", "One", "high", "Ana", changed_on)]
        tables["silver_requirement_mentions"] = list(mentions)
        for name, schema in COLUMNS.items():
            rows = tables.get(name, [])
            spark.createDataFrame(rows, schema).createOrReplaceTempView(name)
        return spark.sql(REQUIREMENTS).first()

    return run


def test_no_work_is_not_started(requirement):
    assert requirement().status == "not_started"
    assert requirement(**task("open")).status == "not_started"


def test_open_pull_request_or_active_task_is_in_progress(requirement):
    opened = MERGED | {"silver_pull_requests": [(8, "open", "Fix")]}

    assert requirement(mentions=[IN_PULL], **opened).status == "in_progress"
    assert requirement(**task("in_progress")).status == "in_progress"


def test_merged_code_needs_a_test_to_be_complete(requirement):
    assert requirement(mentions=[IN_PULL], **MERGED).status == "not_tested"
    row = requirement(mentions=[IN_PULL, IN_TEST], **MERGED)
    assert row.status == "evidence_complete"
    assert row.test_files == ["tests/test_a.py"]


def test_direct_commit_counts_as_code(requirement):
    row = requirement(
        mentions=[("REQ-1", "commit", "c1", "title")],
        silver_commits=[("c1", WORKED, False)],
    )

    assert row.status == "not_tested"


def test_comment_alone_is_not_evidence(requirement):
    row = requirement(mentions=[("REQ-1", "pull_request", "8", "comment")], **MERGED)

    assert row.status == "not_started"


def test_done_task_without_code_needs_review(requirement):
    row = requirement(**task("done"))

    assert row.status == "needs_review"
    assert "no linked code" in row.review_reasons[0]


@pytest.mark.parametrize(
    ("changed_on", "status"),
    [
        (date(2026, 11, 3), "evidence_complete"),
        (date(2026, 11, 4), "evidence_complete"),
        (date(2026, 11, 20), "needs_review"),
    ],
)
def test_change_after_the_code_needs_review(requirement, changed_on, status):
    row = requirement(changed_on, mentions=[IN_PULL, IN_TEST], **MERGED)

    assert row.status == status


def test_decision_fields_are_read(spark):
    text = (
        "# TDR-009: Use UTC\n\n**Problem:** Times\ndiffered.\n\n"
        "**Decision:** Convert `all` times.\n\n**Related file:** `dates.py`\n"
    )
    spark.createDataFrame(
        [("decisions/TDR-009.md", 1, text)],
        "file_path STRING, section_number INT, text STRING",
    ).createOrReplaceTempView("silver_documents")
    row = spark.sql(DECISIONS).first()

    assert (row.decision_id, row.title) == ("TDR-009", "Use UTC")
    assert row.problem == "Times differed."
    assert row.related_file == "dates.py"
    assert row.reason is None


def test_unexplained_change_and_departed_work_are_gaps(spark, requirement):
    requirement(
        silver_tasks=[("TASK-9", "open", "REQ-1", "Finish", "dev_02")],
        silver_pull_requests=[(21, "open", "Value")],
        silver_pull_request_commits=[(21, WORKED, "dev_02")],
    )
    spark.sql(REQUIREMENTS).createOrReplaceTempView("gold_requirements")
    spark.createDataFrame(
        [("dev_02", date(2026, 12, 11))], "developer_id STRING, left_on DATE"
    ).createOrReplaceTempView("silver_developers")
    spark.createDataFrame(
        [
            ("c1", "a.py", "modified", "Update", "dev_02", None),
            ("c2", "b.py", "modified", "Explained", "dev_02", "Because"),
        ],
        "commit_id STRING, file_path STRING, change_type STRING, title STRING, "
        "developer_id STRING, reason STRING",
    ).createOrReplaceTempView("gold_code_changes")
    gaps = {(row.gap, row.item) for row in spark.sql(KNOWLEDGE_GAPS).collect()}

    assert gaps == {
        ("change_without_reason", "c1"),
        ("unfinished_task_of_former_developer", "TASK-9"),
        ("open_pull_request_of_former_developer", "21"),
    }
