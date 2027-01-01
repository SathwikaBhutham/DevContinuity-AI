"""Queries about requirements and everything connected to them."""

from collections.abc import Collection
from typing import NamedTuple

from sqlalchemy import String, cast, literal, null, select, text, tuple_, union_all
from sqlalchemy.orm import Session

from app.database.models import (
    Commit,
    Decision,
    Issue,
    PullRequest,
    Relationship,
    RelationshipEvidence,
    Requirement,
    RequirementReview,
    Task,
)

# Follow links outwards: requirement -> pull request -> commit or decision.
WALK = text(
    """
    WITH RECURSIVE walk AS (
        SELECT relationship_id, to_type, to_id, 1 AS depth
        FROM core.relationships
        WHERE project_id = :project_id
            AND from_type = 'requirement' AND from_id = :requirement_id
            AND removed_at IS NULL AND verification_status <> 'rejected'
        UNION
        SELECT r.relationship_id, r.to_type, r.to_id, w.depth + 1
        FROM walk w
        JOIN core.relationships r
            ON r.project_id = :project_id
            AND r.from_type = w.to_type AND r.from_id = w.to_id
        WHERE w.depth < :max_depth
            AND r.removed_at IS NULL AND r.verification_status <> 'rejected'
    )
    SELECT relationship_id, min(depth) AS depth
    FROM walk
    GROUP BY relationship_id
    """
)


class ItemDetails(NamedTuple):
    """What to show about a linked item."""

    title: str
    status: str | None
    url: str | None


class RequirementRepository:
    """Read requirements inside the caller's transaction."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def find_all(
        self, project_id: str, status: str | None = None
    ) -> list[Requirement]:
        """Return current requirements, optionally with one evidence status."""
        query = select(Requirement).where(
            Requirement.project_id == project_id, Requirement.removed_at.is_(None)
        )
        if status:
            query = query.where(Requirement.evidence_status == status)
        return list(self._session.scalars(query.order_by(Requirement.requirement_id)))

    def get(self, project_id: str, requirement_id: str) -> Requirement | None:
        requirement = self._session.get(Requirement, (project_id, requirement_id))
        return requirement if requirement and not requirement.removed_at else None

    def connected_links(
        self, project_id: str, requirement_id: str, max_depth: int
    ) -> list[tuple[Relationship, int]]:
        """Return each link reachable from the requirement, with its distance."""
        parameters = {
            "project_id": project_id,
            "requirement_id": requirement_id,
            "max_depth": max_depth,
        }
        depths = {
            row.relationship_id: row.depth
            for row in self._session.execute(WALK, parameters)
        }
        links = self._session.scalars(
            select(Relationship).where(Relationship.relationship_id.in_(depths))
        )
        return [(link, depths[link.relationship_id]) for link in links]

    def evidence(
        self, relationship_ids: Collection[int]
    ) -> dict[int, list[RelationshipEvidence]]:
        """Return the evidence of each link in one query."""
        found: dict[int, list[RelationshipEvidence]] = {}
        query = (
            select(RelationshipEvidence)
            .where(RelationshipEvidence.relationship_id.in_(relationship_ids))
            .order_by(RelationshipEvidence.evidence_id)
        )
        for row in self._session.scalars(query):
            found.setdefault(row.relationship_id, []).append(row)
        return found

    def details(
        self, project_id: str, items: Collection[tuple[str, str]]
    ) -> dict[tuple[str, str], ItemDetails]:
        """Return titles and statuses for items of different types together."""
        sources = [
            ("task", Task, Task.task_id, Task.description, Task.status, null()),
            (
                "pull_request", PullRequest, PullRequest.pull_request,
                PullRequest.title, PullRequest.status, PullRequest.source_url,
            ),
            (
                "commit", Commit, Commit.commit_id, Commit.title, null(),
                Commit.source_url,
            ),
            ("issue", Issue, Issue.issue, Issue.title, Issue.status, Issue.source_url),
            (
                "decision", Decision, Decision.decision_id, Decision.title, null(),
                null(),
            ),
        ]
        every_item = union_all(
            *(
                select(
                    literal(kind).label("kind"),
                    cast(key, String).label("item_id"),
                    title.label("title"),
                    cast(status, String).label("status"),
                    cast(url, String).label("url"),
                ).where(model.project_id == project_id)
                for kind, model, key, title, status, url in sources
            )
        ).subquery()
        wanted = tuple_(every_item.c.kind, every_item.c.item_id).in_(list(items))
        rows = self._session.execute(select(every_item).where(wanted))
        return {
            (row.kind, row.item_id): ItemDetails(
                row.title or row.item_id, row.status, row.url
            )
            for row in rows
        }

    def latest_review(
        self, project_id: str, requirement_id: str
    ) -> RequirementReview | None:
        return self._session.scalars(
            select(RequirementReview)
            .where(
                RequirementReview.project_id == project_id,
                RequirementReview.requirement_id == requirement_id,
            )
            .order_by(RequirementReview.review_id.desc())
            .limit(1)
        ).first()
