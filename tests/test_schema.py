"""Integration tests for the rules the database itself enforces."""

from datetime import UTC, date, datetime

import pytest
from psycopg.errors import InsufficientPrivilege
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError, ProgrammingError
from sqlalchemy.orm import Session

from app.database.connection import get_engine, session_scope
from app.database.models import (
    Project,
    Relationship,
    Requirement,
    RequirementReview,
)

pytestmark = pytest.mark.integration
PROJECT = "schema-test"


@pytest.fixture
def session():
    """Give each test a project and undo everything afterwards."""
    with Session(get_engine()) as session:
        session.add(Project(project_id=PROJECT, name="Test"))
        session.flush()
        yield session
        session.rollback()


def link(**changes):
    values = {
        "project_id": PROJECT,
        "from_type": "requirement",
        "from_id": "REQ-1",
        "relationship_type": "implemented_by",
        "to_type": "pull_request",
        "to_id": "8",
        "origin": "documented",
    }
    return Relationship(**(values | changes))


def test_valid_links_are_accepted(session):
    session.add_all(
        [
            link(),
            link(to_id="9", origin="suggested", confidence=0.72),
            link(
                to_id="10",
                origin="manual",
                verification_status="verified",
                verified_by="Maya",
                verified_at=datetime.now(UTC),
            ),
        ]
    )
    session.flush()


@pytest.mark.parametrize(
    ("changes", "rule"),
    [
        ({"origin": "suggested", "confidence": 1.5}, "confidence_range"),
        ({"origin": "suggested"}, "confidence_only_for_suggestions"),
        ({"confidence": 0.9}, "confidence_only_for_suggestions"),
        ({"verification_status": "verified"}, "decision_has_person_and_time"),
        ({"verified_by": "Maya"}, "decision_has_person_and_time"),
        ({"origin": "guess"}, "origin"),
    ],
)
def test_impossible_links_are_refused(session, changes, rule):
    session.add(link(**changes))

    with pytest.raises(IntegrityError, match=rule):
        session.flush()


def test_same_link_cannot_be_saved_twice(session):
    session.add_all([link(), link()])

    with pytest.raises(IntegrityError, match="uq_relationships_link"):
        session.flush()


def add_review(session):
    session.add(
        Requirement(
            project_id=PROJECT,
            requirement_id="REQ-1",
            title="One",
            acceptance_criteria=["Works"],
            priority="high",
            created_on=date(2026, 9, 7),
            file_path="requirements.docx",
            evidence_status="evidence_complete",
            review_reasons=[],
        )
    )
    session.flush()
    session.add(
        RequirementReview(
            project_id=PROJECT,
            requirement_id="REQ-1",
            decision="completed",
            reviewed_by="Maya",
        )
    )
    session.flush()


@pytest.mark.parametrize(
    "statement",
    [
        "UPDATE core.requirement_reviews SET reviewed_by = 'Someone else'",
        "DELETE FROM core.requirement_reviews",
    ],
)
def test_reviews_cannot_be_changed_or_deleted(session, statement):
    add_review(session)

    with pytest.raises(ProgrammingError) as error:
        session.execute(text(statement))
    assert isinstance(error.value.orig, InsufficientPrivilege)


def test_failed_work_is_undone():
    with pytest.raises(RuntimeError):
        with session_scope() as session:
            session.add(Project(project_id=PROJECT, name="Test"))
            session.flush()
            raise RuntimeError("something failed")

    with session_scope() as session:
        found = select(func.count()).where(Project.project_id == PROJECT)
        assert session.scalar(found) == 0
