"""Integration tests: imports update data but respect people's decisions."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import get_engine
from app.database.models import Developer, Relationship, RelationshipEvidence
from app.database.repositories.imports import Changes, ImportRepository
from app.processing.links import Evidence, Link

pytestmark = pytest.mark.integration
PROJECT = "import-test"
LINK = Link("requirement", "REQ-1", "implemented_by", "pull_request", "8")
PROOF = {Evidence("title", "REQ-1: Fix")}


@pytest.fixture
def session():
    with Session(get_engine()) as session:
        yield session
        session.rollback()


@pytest.fixture
def imports(session):
    repository = ImportRepository(session, PROJECT)
    repository.save_project("Import test")
    return repository


def developer(number, name="Maya"):
    return {"developer_id": f"dev_{number}", "name": name, "role": None, "emails": []}


def saved_link(session):
    session.expire_all()
    return session.scalars(
        select(Relationship).where(Relationship.project_id == PROJECT)
    ).one()


def test_rows_are_added_updated_removed_and_restored(session, imports):
    first, second = developer(1), developer(2)

    assert imports.save_rows(Developer, [first, second]) == Changes(2, 0, 0)
    assert imports.save_rows(Developer, [first, second]) == Changes(0, 0, 0)
    assert imports.save_rows(Developer, [developer(1, "Mia")]) == Changes(0, 1, 1)

    gone = session.get(Developer, (PROJECT, "dev_2"), populate_existing=True)
    assert gone.removed_at is not None

    assert imports.save_rows(Developer, [developer(1, "Mia"), second]) == Changes(0, 1)
    session.refresh(gone)
    assert gone.removed_at is None
    assert imports.save_rows(Developer, []) == Changes(0, 0, 2)


def test_another_project_is_not_touched(session, imports):
    imports.save_rows(Developer, [developer(1)])
    other = ImportRepository(session, "other-import-test")
    other.save_project("Other")

    assert other.save_rows(Developer, [developer(2)]) == Changes(1, 0, 0)
    mine = session.get(Developer, (PROJECT, "dev_1"), populate_existing=True)
    assert mine.removed_at is None


def test_rejected_link_stays_rejected(session, imports):
    imports.save_links({LINK: PROOF})
    link = saved_link(session)
    link.verification_status = "rejected"
    link.verified_by, link.verified_at = "Maya", datetime.now(UTC)
    session.flush()

    assert imports.save_links({LINK: PROOF}) == Changes()
    assert imports.save_links({}) == Changes(0, 0, 1)
    assert imports.save_links({LINK: PROOF}) == Changes(0, 1, 0)

    link = saved_link(session)
    assert (link.verification_status, link.verified_by) == ("rejected", "Maya")
    assert link.removed_at is None


def test_suggestion_becomes_documented_when_text_is_found(session, imports):
    session.add(
        Relationship(
            project_id=PROJECT, **LINK._asdict(), origin="suggested", confidence=0.8
        )
    )
    session.flush()

    assert imports.save_links({LINK: PROOF}) == Changes(0, 1, 0)
    link = saved_link(session)
    assert (link.origin, link.confidence) == ("documented", None)


def test_manual_link_is_never_removed_or_relabelled(session, imports):
    session.add(
        Relationship(
            project_id=PROJECT,
            **LINK._asdict(),
            origin="manual",
            verification_status="verified",
            verified_by="Maya",
            verified_at=datetime.now(UTC),
        )
    )
    session.flush()

    assert imports.save_links({}) == Changes()
    assert imports.save_links({LINK: PROOF}) == Changes()
    link = saved_link(session)
    assert (link.origin, link.removed_at) == ("manual", None)


def test_evidence_follows_the_source(session, imports):
    imports.save_links({LINK: PROOF})
    imports.save_links({LINK: {Evidence("title", "REQ-1: Fix totals")}})

    found = session.scalars(
        select(RelationshipEvidence.excerpt).where(
            RelationshipEvidence.relationship_id == saved_link(session).relationship_id
        )
    )
    assert found.all() == ["REQ-1: Fix totals"]
