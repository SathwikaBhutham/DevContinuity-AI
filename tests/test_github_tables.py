"""Unit tests for cleaning commits, pull requests and issues."""

import json
from datetime import datetime

import pytest

pytest.importorskip("pyspark")

from pyspark.sql import functions as F

from app.processing import github_tables as github


def records(spark, schema, *payloads):
    """Build Bronze-like rows from plain dictionaries."""
    rows = [
        ("demo", str(number), "https://example.com", datetime(2026, 12, 30),
         json.dumps(payload))
        for number, payload in enumerate(payloads, start=1)
    ]
    table = spark.createDataFrame(
        rows,
        "project_id STRING, source_id STRING, source_url STRING, "
        "ingested_at TIMESTAMP, json STRING",
    )
    return table.withColumn("payload", F.from_json("json", schema)).drop("json")


def commit(message, email="amehta@laptop.example.com", parents=1):
    author = {"name": "A", "email": email, "date": "2026-10-08T18:35:00+05:30"}
    return {
        "sha": "c1",
        "commit": {"message": message, "author": author},
        "parents": [{"sha": "x"}] * parents,
        "stats": {"additions": 1, "deletions": 0},
        "files": [{"filename": "a.sql", "status": "modified", "additions": 1}],
    }


@pytest.fixture
def developers(spark):
    return spark.createDataFrame(
        [("demo", "dev_02", ["arjun.mehta@example.com", "amehta@laptop.example.com"])],
        "project_id STRING, developer_id STRING, emails ARRAY<STRING>",
    )


def test_commit_is_split_dated_and_matched(spark, developers):
    bronze = records(
        spark,
        github.COMMIT_PAYLOAD,
        commit("REQ-024: Fix revenue\n\nCancelled orders\nare excluded."),
        commit("Short", email="AMehta@Laptop.example.com"),
        commit("Unknown", email="someone@example.com"),
    )
    commits = github.clean_commits(bronze, developers).withColumn(
        "utc_time", F.date_format("authored_at", "yyyy-MM-dd HH:mm")
    )
    first, second, third = commits.orderBy("commit_id").collect()

    assert first.title == "REQ-024: Fix revenue"
    assert first.description == "Cancelled orders\nare excluded."
    assert first.utc_time == "2026-10-08 13:05"
    assert second.description is None
    assert [row.developer_id for row in (first, second, third)] == [
        "dev_02", "dev_02", None
    ]


def test_merge_commits_are_marked_and_their_files_skipped(spark, developers):
    bronze = records(
        spark, github.COMMIT_PAYLOAD, commit("Change"), commit("Merge", parents=2)
    )
    commits = github.clean_commits(bronze, developers).orderBy("commit_id").collect()
    files = github.clean_commit_files(bronze).collect()

    assert [row.is_merge for row in commits] == [False, True]
    assert [(row.commit_id, row.file_path) for row in files] == [("1", "a.sql")]


def pull(number, state, merged_at=None):
    return {
        "pull_request": {
            "number": number, "title": " Fix ", "body": "", "state": state,
            "merged_at": merged_at, "head": {"ref": "fix"},
        },
        "commits": [commit("First"), commit("Second")],
        "files": [{"filename": "a.sql"}],
        "comments": [{"body": "Please add a test."}],
        "reviews": [{"body": ""}],
        "review_comments": [],
    }


def test_pull_request_status_and_comments(spark):
    bronze = records(
        spark,
        github.PULL_REQUEST_PAYLOAD,
        pull(1, "closed", "2026-12-30T15:00:00Z"),
        pull(2, "closed"),
        pull(3, "open"),
    )
    rows = github.clean_pull_requests(bronze).orderBy("pull_request").collect()

    assert [row.status for row in rows] == ["merged", "closed", "open"]
    assert rows[0].title == "Fix"
    assert rows[0].description is None
    assert rows[0].file_paths == ["a.sql"]
    assert rows[0].comments == ["Please add a test."]


def test_pull_request_commits_keep_their_order(spark, developers):
    bronze = records(spark, github.PULL_REQUEST_PAYLOAD, pull(1, "open"))
    rows = github.clean_pull_request_commits(bronze, developers)

    assert [
        (row.position, row.title, row.developer_id)
        for row in rows.orderBy("position").collect()
    ] == [(1, "First", "dev_02"), (2, "Second", "dev_02")]


def test_issue_keeps_labels_and_comments(spark):
    issue = {
        "issue": {
            "number": 7, "title": "Totals differ", "body": "One cent.",
            "state": "open", "labels": [{"name": "bug"}],
        },
        "comments": [],
    }
    [row] = github.clean_issues(records(spark, github.ISSUE_PAYLOAD, issue)).collect()

    assert (row.issue, row.status, row.labels) == (7, "open", ["bug"])
    assert row.comments == []
