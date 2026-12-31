"""Unit tests for reading requirements and finding mentions."""

from datetime import date, datetime

import pytest

pytest.importorskip("pyspark")

from app.processing.requirements import clean_requirements, find_mentions

SECTION = "project_id STRING, file_path STRING, location STRING, text STRING, " \
    "ingested_at TIMESTAMP"
VALID = "Priority: High\nOwner: Finance\nCreated: 2026-10-01\n" \
    "Description: Completed orders only.\nAcceptance criteria:\n- One\n- Two"


def read(spark, *sections):
    rows = [("demo", "r.docx", place, body, datetime(2026, 12, 30))
            for place, body in sections]
    table = clean_requirements(spark.createDataFrame(rows, SECTION))
    return table.orderBy("requirement_id").collect()


def test_requirement_fields_are_read(spark):
    [row] = read(spark, ("start", "Introduction"), ("REQ-024: Revenue", VALID))

    assert (row.requirement_id, row.title) == ("REQ-024", "Revenue")
    assert (row.priority, row.owner) == ("high", "Finance")
    assert row.description == "Completed orders only."
    assert row.acceptance_criteria == ["One", "Two"]
    assert (row.created_on, row.changed_on) == (date(2026, 10, 1), None)
    assert row.problems == []


def test_incomplete_requirement_lists_its_problems(spark):
    [row] = read(spark, ("REQ-1: Empty", "Changed: soon"))

    assert row.problems == [
        "Unknown priority: (empty)",
        "Invalid created date: (empty)",
        "Invalid changed date: soon",
        "No acceptance criteria: REQ-1",
    ]


def test_same_id_in_two_places_is_a_problem(spark):
    rows = read(spark, ("REQ-1: First", VALID), ("REQ-1: Second", VALID))

    assert [row.problems for row in rows] == [["Defined twice: REQ-1"]] * 2


@pytest.fixture
def mentions(spark):
    """Find mentions in small tables. Missing tables are empty."""

    def run(**given):
        columns = {
            "tasks": "task_id STRING, requirement_id STRING",
            "commits": "commit_id STRING, title STRING, description STRING",
            "commit_files": "commit_id STRING, file_path STRING, patch STRING",
            "pull_requests": "pull_request INT, title STRING, description STRING, "
            "comments ARRAY<STRING>",
            "pull_request_commits": "pull_request INT, commit_id STRING, title STRING",
            "issues": "issue INT, title STRING, description STRING, "
            "comments ARRAY<STRING>",
            "documents": "file_path STRING, location STRING, text STRING",
            "requirements": "requirement_id STRING",
        }
        given.setdefault("requirements", [("REQ-024",)])
        tables = {
            name: spark.createDataFrame(
                [("demo", *row) for row in given.get(name, [])],
                f"project_id STRING, {schema}",
            )
            for name, schema in columns.items()
        }
        rows = find_mentions(**tables).orderBy("source_type", "place").collect()
        found = [
            (r.requirement_id, r.source_type, r.source_id, r.place) for r in rows
        ]
        return found, rows

    return run


def test_mentions_come_with_evidence(mentions):
    found, rows = mentions(
        tasks=[("TASK-018", "REQ-024"), ("TASK-023", None)],
        pull_requests=[(8, "Fix", "Adds a rule.\nImplements req-024.", ["ok"])],
    )

    assert found == [
        ("REQ-024", "pull_request", "8", "description"),
        ("REQ-024", "task", "TASK-018", "requirement_id"),
    ]
    assert rows[0].excerpt == "Implements req-024."


def test_only_added_lines_count_and_tests_are_separate(mentions):
    found, _ = mentions(
        commit_files=[
            ("c1", "tests/test_revenue.py", "@@ -1 +1 @@\n-# REQ-001\n+# REQ-024"),
            ("c1", "sql/revenue.sql", "@@ -1 +1 @@\n REQ-024\n+SELECT 1"),
            ("c2", "sql/latest.sql", "@@ -0,0 +1 @@\n+-- REQ-024"),
            ("c3", "logo.png", None),
        ]
    )

    assert found == [
        ("REQ-024", "code_file", "sql/latest.sql", "commit c2"),
        ("REQ-024", "test_file", "tests/test_revenue.py", "commit c1"),
    ]


def test_own_definition_is_skipped_and_unknown_ids_are_marked(mentions):
    _, rows = mentions(
        documents=[
            ("r.docx", "REQ-024: Revenue", "REQ-024: Revenue\nSee REQ-999."),
            ("notes.txt", "full text", "REQ-024 was discussed."),
        ]
    )

    assert {(r.requirement_id, r.source_id, r.is_known) for r in rows} == {
        ("REQ-024", "notes.txt", True),
        ("REQ-999", "r.docx", False),
    }
