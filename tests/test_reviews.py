"""Integration tests for recording people's decisions."""

from datetime import UTC, date, datetime, timedelta

import pytest

pytest.importorskip("fastapi")

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api import main
from app.api.dependencies import get_session
from app.database.connection import get_engine
from app.database.models import Project, Relationship, Requirement, RequirementReview
from app.database.repositories.imports import ImportRepository
from app.processing.links import Evidence, Link

pytestmark = pytest.mark.integration
PROJECT = "review-test"
URL = f"/api/projects/{PROJECT}"
REVIEWS = f"{URL}/requirements/REQ-1/reviews"
LINK = Link("requirement", "REQ-1", "has_task", "task", "T1")


@pytest.fixture
def session():
    """Use one transaction for the test and the API, then undo it."""
    with Session(get_engine()) as session:
        session.add(Project(project_id=PROJECT, name="Test"))
        session.flush()
        session.add(
            Requirement(
                project_id=PROJECT,
                requirement_id="REQ-1",
                title="Revenue",
                acceptance_criteria=[],
                priority="high",
                created_on=date(2026, 9, 7),
                file_path="requirements.docx",
                evidence_status="not_tested",
                review_reasons=[],
            )
        )
        session.flush()
        main.app.dependency_overrides[get_session] = lambda: session
        yield session
        main.app.dependency_overrides.clear()
        session.rollback()


@pytest.fixture
def client():
    return TestClient(main.app, raise_server_exceptions=False)


def save_link(session):
    links = {LINK: [Evidence("requirement_id", "REQ-1")]}
    ImportRepository(session, PROJECT).save_links(links)
    return session.scalars(
        select(Relationship).where(Relationship.project_id == PROJECT)
    ).one()


def test_reviews_are_kept_as_history(session, client):
    first = {"decision": "not_completed", "reviewed_by": " Maya "}
    second = {"decision": "completed", "reviewed_by": "Arjun", "comment": "Checked."}
    created = client.post(REVIEWS, json=first)
    client.post(REVIEWS, json=second)

    assert (created.status_code, created.json()["reviewed_by"]) == (201, "Maya")
    count = select(func.count()).where(RequirementReview.project_id == PROJECT)
    assert session.scalar(count) == 2
    trace = client.get(f"{URL}/requirements/REQ-1/trace").json()
    assert trace["latest_review"]["reviewed_by"] == "Arjun"
    assert trace["requirement"]["evidence_status"] == "not_tested"


def test_completing_without_evidence_needs_a_comment(session, client):
    review = {"decision": "completed", "reviewed_by": "Maya"}
    refused = client.post(REVIEWS, json=review)

    assert refused.status_code == 409
    assert "not_tested" in refused.json()["detail"]
    session.get(Requirement, (PROJECT, "REQ-1")).evidence_status = "evidence_complete"
    assert client.post(REVIEWS, json=review).status_code == 201


@pytest.mark.parametrize(
    "review",
    [
        {"decision": "done", "reviewed_by": "Maya"},
        {"decision": "not_completed", "reviewed_by": "  "},
        {"decision": "not_completed"},
    ],
)
def test_invalid_reviews_are_refused(session, client, review):
    assert client.post(REVIEWS, json=review).status_code == 422


def test_review_is_outdated_after_new_code(session, client):
    client.post(REVIEWS, json={"decision": "not_completed", "reviewed_by": "Maya"})
    trace = f"{URL}/requirements/REQ-1/trace"
    assert client.get(trace).json()["latest_review"]["outdated"] is False

    requirement = session.get(Requirement, (PROJECT, "REQ-1"))
    requirement.last_code_at = datetime.now(UTC) + timedelta(hours=1)
    assert client.get(trace).json()["latest_review"]["outdated"] is True


def test_link_can_be_rejected_and_restored(session, client):
    url = f"{URL}/links/{save_link(session).relationship_id}/verification"
    trace = f"{URL}/requirements/REQ-1/trace"

    rejected = client.put(url, json={"status": "rejected", "decided_by": "Maya"}).json()
    assert (rejected["verified_by"], rejected["verified_at"] is None) == ("Maya", False)
    assert client.get(trace).json()["items"] == []

    undone = client.put(url, json={"status": "unverified", "decided_by": "Maya"}).json()
    assert (undone["verified_by"], undone["verified_at"]) == (None, None)
    assert len(client.get(trace).json()["items"]) == 1


def test_loading_again_keeps_the_decision(session, client):
    url = f"{URL}/links/{save_link(session).relationship_id}/verification"
    client.put(url, json={"status": "verified", "decided_by": "Maya"})
    link = save_link(session)
    session.refresh(link)

    assert (link.verification_status, link.verified_by) == ("verified", "Maya")


def test_unknown_items_give_404(session, client):
    review = {"decision": "not_completed", "reviewed_by": "Maya"}
    decision = {"status": "verified", "decided_by": "Maya"}
    link_id = save_link(session).relationship_id
    other = f"/api/projects/other/links/{link_id}/verification"

    wrong = client.post(f"{URL}/requirements/REQ-9/reviews", json=review)
    assert wrong.status_code == 404
    assert client.put(other, json=decision).status_code == 404


def test_failed_save_is_not_reported_as_success(session, client):
    def failing():
        yield session
        raise RuntimeError("The save failed")

    main.app.dependency_overrides[get_session] = failing
    review = {"decision": "not_completed", "reviewed_by": "Maya"}
    assert client.post(REVIEWS, json=review).status_code == 500
