"""Unit tests for finding documented links."""

from app.processing.links import Evidence, Link, find_links


def mention(source_type, source_id, place="title", is_known=True, text="REQ-1"):
    return {
        "requirement_id": "REQ-1",
        "source_type": source_type,
        "source_id": source_id,
        "place": place,
        "excerpt": text,
        "is_known": is_known,
    }


def find(mentions=(), pulls=(), commits=(), issues=(), decisions=()):
    return find_links(mentions, pulls, commits, issues, decisions)


def test_each_source_gets_the_right_kind_of_link():
    decisions = [{"decision_id": "TDR-001", "file_path": "decisions/TDR-001.md"}]
    links = find(
        mentions=[
            mention("task", "TASK-1"),
            mention("pull_request", "8", "description"),
            mention("pull_request", "9", "comment"),
            mention("test_file", "tests/test_a.py"),
            mention("document", "decisions/TDR-001.md"),
            mention("document", "notes.txt"),
        ],
        decisions=decisions,
    )

    assert {(link.relationship_type, link.to_type, link.to_id) for link in links} == {
        ("has_task", "task", "TASK-1"),
        ("implemented_by", "pull_request", "8"),
        ("discussed_in", "pull_request", "9"),
        ("tested_by", "test_file", "tests/test_a.py"),
        ("decided_in", "decision", "TDR-001"),
        ("described_in", "document", "notes.txt"),
    }


def test_one_link_keeps_all_its_evidence():
    links = find(
        mentions=[
            mention("pull_request", "8", "title", text="REQ-1: Fix"),
            mention("pull_request", "8", "description", text="Implements REQ-1"),
        ]
    )
    link = Link("requirement", "REQ-1", "implemented_by", "pull_request", "8")

    assert links == {
        link: {
            Evidence("title", "REQ-1: Fix"),
            Evidence("description", "Implements REQ-1"),
        }
    }


def test_unknown_requirement_is_not_linked():
    assert find(mentions=[mention("issue", "7", is_known=False)]) == {}


def test_pull_request_text_links_issues_and_decisions():
    links = find(
        pulls=[
            {
                "pull_request": 8,
                "description": "Fixes #1 and closes #99.\nSee tdr-001.",
            },
            {"pull_request": 9, "description": "Related to #1. See TDR-404."},
            {"pull_request": 10, "description": None},
        ],
        issues=[{"issue": 1}],
        decisions=[{"decision_id": "TDR-001", "file_path": "d.md"}],
    )

    assert set(links) == {
        Link("issue", "1", "fixed_by", "pull_request", "8"),
        Link("pull_request", "8", "explained_by", "decision", "TDR-001"),
    }


def test_pull_request_contains_its_commits():
    [link] = find(commits=[{"pull_request": 8, "commit_id": "c1", "title": "Fix"}])

    assert link == Link("pull_request", "8", "contains", "commit", "c1")
