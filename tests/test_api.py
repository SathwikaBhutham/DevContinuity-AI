"""Integration tests for the requirement API."""

from datetime import UTC, date, datetime

import pytest

pytest.importorskip("fastapi")

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.api import main
from app.api.dependencies import get_session
from app.database.connection import get_engine
from app.database.models import (
    Commit,
    CommitFile,
    Project,
    PullRequest,
    Relationship,
    RelationshipEvidence,
    Requirement,
    RequirementReview,
)

pytestmark = pytest.mark.integration
PROJECT = "api-test"
URL = f"/api/projects/{PROJECT}/requirements"


def requirement(number, status):
    return Requirement(
        project_id=PROJECT,
        requirement_id=f"REQ-{number}",
        title=f"Title {number}",
        acceptance_criteria=["Works"],
        priority="high",
        created_on=date(2026, 9, 7),
        file_path="requirements.docx",
        evidence_status=status,
        review_reasons=[],
    )


def link(from_type, from_id, kind, to_type, to_id, **changes):
    return Relationship(
        project_id=PROJECT,
        from_type=from_type,
        from_id=from_id,
        relationship_type=kind,
        to_type=to_type,
        to_id=to_id,
        origin="documented",
        **changes,
    )


@pytest.fixture
def session():
    """Use one transaction for the test and the API, then undo it."""
    with Session(get_engine()) as session:
        session.add(Project(project_id=PROJECT, name="Test"))
        session.flush()
        session.add_all([requirement(1, "not_tested"), requirement(2, "not_started")])
        session.flush()
        main.app.dependency_overrides[get_session] = lambda: session
        yield session
        main.app.dependency_overrides.clear()
        session.rollback()


@pytest.fixture
def client():
    return TestClient(main.app)


def test_requirements_can_be_filtered(session, client):
    everything = client.get(URL).json()
    filtered = client.get(URL, params={"status": "not_tested"}).json()

    assert [row["requirement_id"] for row in everything] == ["REQ-1", "REQ-2"]
    assert [row["requirement_id"] for row in filtered] == ["REQ-1"]
    assert client.get(URL, params={"status": "finished"}).status_code == 422


def test_trace_follows_links_and_shows_evidence(session, client):
    pull = link("requirement", "REQ-1", "implemented_by", "pull_request", "8")
    session.add_all(
        [
            pull,
            link("pull_request", "8", "contains", "commit", "abc"),
            PullRequest(
                project_id=PROJECT,
                pull_request=8,
                title="Fix revenue",
                status="merged",
                branch="fix",
                created_at=datetime.now(UTC),
            ),
        ]
    )
    session.flush()
    session.add(
        RelationshipEvidence(
            relationship_id=pull.relationship_id,
            place="title",
            excerpt="Implements REQ-1",
        )
    )
    session.flush()
    first, second = client.get(f"{URL}/REQ-1/trace").json()["items"]

    assert (first["type"], first["id"], first["depth"]) == ("pull_request", "8", 1)
    assert (first["title"], first["status"]) == ("Fix revenue", "merged")
    assert first["links"][0]["evidence"] == [
        {"place": "title", "excerpt": "Implements REQ-1"}
    ]
    assert (second["type"], second["title"], second["depth"]) == ("commit", "abc", 2)


def test_rejected_and_removed_links_are_hidden(session, client):
    now = datetime.now(UTC)
    session.add_all(
        [
            link(
                "requirement", "REQ-1", "implemented_by", "pull_request", "8",
                verification_status="rejected", verified_by="Maya", verified_at=now,
            ),
            link("pull_request", "8", "contains", "commit", "abc"),
            link("requirement", "REQ-1", "has_task", "task", "T1", removed_at=now),
        ]
    )
    session.flush()

    assert client.get(f"{URL}/REQ-1/trace").json()["items"] == []


def test_links_in_a_circle_do_not_loop_forever(session, client):
    session.add_all(
        [
            link("requirement", "REQ-1", "discussed_in", "issue", "1"),
            link("issue", "1", "fixed_by", "pull_request", "8"),
            link("pull_request", "8", "explained_by", "issue", "1"),
        ]
    )
    session.flush()
    items = client.get(f"{URL}/REQ-1/trace").json()["items"]

    assert [(item["type"], item["depth"]) for item in items] == [
        ("issue", 1), ("pull_request", 2)
    ]


def test_latest_review_is_shown(session, client):
    for decision in ("not_completed", "completed"):
        session.add(
            RequirementReview(
                project_id=PROJECT,
                requirement_id="REQ-1",
                decision=decision,
                reviewed_by="Maya",
            )
        )
        session.flush()

    review = client.get(f"{URL}/REQ-1/trace").json()["latest_review"]
    assert (review["decision"], review["reviewed_by"]) == ("completed", "Maya")


def test_unknown_requirement_gives_404(session, client):
    response = client.get(f"{URL}/REQ-999/trace")

    assert response.status_code == 404
    assert "REQ-999" in response.json()["detail"]


def test_health_reports_a_missing_database(client, monkeypatch):
    def unavailable():
        raise OperationalError("SELECT 1", {}, Exception("offline"))

    assert client.get("/health/live").status_code == 200
    assert client.get("/health/ready").status_code == 200
    monkeypatch.setattr(main, "check_connection", unavailable)
    assert client.get("/health/live").status_code == 200
    assert client.get("/health/ready").status_code == 503


def test_changes_linked_to_requirement(session, client):
    """Get commits linked to a requirement."""
    commit = Commit(
        project_id=PROJECT,
        commit_id="abc123",
        title="Fix payment flow",
        author_name="Alice",
        authored_at=datetime.now(UTC),
        additions=50,
        deletions=10,
        is_merge=False,
    )
    session.add_all([commit, link("commit", "abc123", "implements", "requirement", "REQ-1")])
    session.flush()

    changes = client.get(f"/api/projects/{PROJECT}/requirements/REQ-1/changes").json()

    assert changes["total_changes"] == 1
    assert changes["changes"][0]["commit_id"] == "abc123"
    assert changes["changes"][0]["title"] == "Fix payment flow"
    assert changes["changes"][0]["linked_requirement_ids"] == ["REQ-1"]
    assert changes["changes"][0]["additions"] == 50


def test_unlinked_changes_found(session, client):
    """Find commits without documented reasons."""
    linked = Commit(
        project_id=PROJECT,
        commit_id="linked",
        title="Fix issue",
        author_name="Alice",
        authored_at=datetime.now(UTC),
        additions=10,
        deletions=5,
        is_merge=False,
    )
    unlinked = Commit(
        project_id=PROJECT,
        commit_id="orphan",
        title="Mysterious change",
        author_name="Bob",
        authored_at=datetime.now(UTC),
        additions=20,
        deletions=15,
        is_merge=False,
    )
    session.add_all([
        linked,
        unlinked,
        link("commit", "linked", "implements", "requirement", "REQ-1"),
    ])
    session.flush()

    result = client.get(f"/api/projects/{PROJECT}/changes/unlinked").json()

    assert result["total_unlinked"] == 1
    assert result["changes"][0]["commit_id"] == "orphan"
    assert result["changes"][0]["linked_requirement_ids"] == []


def test_find_duplicate_requirements(session, client):
    """Find requirements that are similar."""
    # The fixture already creates REQ-1 and REQ-2
    # Just query to ensure API works
    result = client.get(f"/api/projects/{PROJECT}/duplicates").json()

    # Should find duplicates (REQ-1 and REQ-2 have same structure and similar titles)
    assert "total_matches" in result
    assert "groups" in result
    assert "matches" in result
    assert result["project_id"] == PROJECT
    assert result["total_matches"] >= 1  # Should find at least one pair


def test_get_project_handover(session, client):
    """Generate a handover report for the project."""
    result = client.get(f"/api/projects/{PROJECT}/handover").json()

    # Should have all expected fields
    assert result["project_id"] == PROJECT
    assert "report_id" in result
    assert "summary" in result
    assert "completed_items" in result
    assert "in_progress_items" in result
    assert "open_issues" in result
    assert result["total_changes"] >= 0


def test_get_handover_summary(session, client):
    """Get a concise handover summary."""
    result = client.get(f"/api/projects/{PROJECT}/handover/summary").json()

    # Should have summary fields
    assert result["project_id"] == PROJECT
    assert "completion_rate" in result
    assert "total_completed" in result
    assert "total_in_progress" in result
    assert "total_open" in result
    assert "recommendations" in result


def test_ai_health_check(session, client):
    """Check if AI assistant is healthy."""
    result = client.get(f"/api/projects/{PROJECT}/ai/health").json()

    assert result["project_id"] == PROJECT
    assert "ollama" in result
    assert "ready" in result
    assert isinstance(result["ready"], bool)


def test_ai_info(session, client):
    """Get AI assistant information."""
    result = client.get(f"/api/projects/{PROJECT}/ai/info").json()

    assert result["project_id"] == PROJECT
    assert "model" in result
    assert "features" in result
    assert isinstance(result["features"], list)
