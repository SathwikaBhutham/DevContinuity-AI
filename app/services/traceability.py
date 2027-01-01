"""Answer questions about requirements and their evidence."""

from datetime import date, datetime
from typing import Self

from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.database.models import (
    Relationship,
    RelationshipEvidence,
    Requirement,
    RequirementReview,
)
from app.database.repositories.requirements import (
    ItemDetails,
    RequirementRepository,
)

MAX_DEPTH = 3


class NotFoundError(LookupError):
    """The requested item does not exist."""


class FromDatabase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class RequirementSummary(FromDatabase):
    requirement_id: str
    title: str
    priority: str
    owner: str | None
    evidence_status: str
    review_reasons: list[str]


class RequirementDetails(RequirementSummary):
    description: str | None
    acceptance_criteria: list[str]
    created_on: date
    changed_on: date | None
    last_code_at: datetime | None


class EvidenceText(FromDatabase):
    place: str
    excerpt: str


class LinkDetails(FromDatabase):
    relationship_id: int
    from_type: str
    from_id: str
    relationship_type: str
    origin: str
    confidence: float | None
    verification_status: str
    evidence: list[EvidenceText] = []


class TraceItem(BaseModel):
    """One item connected to the requirement, and every link that leads to it."""

    type: str
    id: str
    title: str
    status: str | None
    url: str | None
    depth: int
    links: list[LinkDetails]


class Review(FromDatabase):
    decision: str
    reviewed_by: str
    comment: str | None
    reviewed_at: datetime
    outdated: bool = False

    @classmethod
    def from_row(cls, row: RequirementReview, requirement: Requirement) -> Self:
        """Mark the review as outdated if something changed after it."""
        code, text = requirement.last_code_at, requirement.changed_on
        review = cls.model_validate(row)
        review.outdated = bool(
            (code and code > row.reviewed_at)
            or (text and text > row.reviewed_at.date())
        )
        return review


class Trace(BaseModel):
    requirement: RequirementDetails
    latest_review: Review | None
    items: list[TraceItem]


class TraceabilityService:
    """Combine repository results into answers."""

    def __init__(self, session: Session) -> None:
        self._requirements = RequirementRepository(session)

    def list_requirements(
        self, project_id: str, status: str | None = None
    ) -> list[RequirementSummary]:
        rows = self._requirements.find_all(project_id, status)
        return [RequirementSummary.model_validate(row) for row in rows]

    def trace(self, project_id: str, requirement_id: str) -> Trace:
        """Return the requirement with everything connected to it."""
        requirement = self._requirements.get(project_id, requirement_id)
        if requirement is None:
            raise NotFoundError(f"{requirement_id} was not found in {project_id}.")

        found = self._requirements.connected_links(
            project_id, requirement_id, MAX_DEPTH
        )
        evidence = self._requirements.evidence(
            [link.relationship_id for link, _ in found]
        )
        keys = {(link.to_type, link.to_id) for link, _ in found}
        details = self._requirements.details(project_id, keys)

        items: dict[tuple[str, str], TraceItem] = {}
        for link, depth in sorted(found, key=lambda pair: pair[1]):
            key = (link.to_type, link.to_id)
            if key not in items:
                shown = details.get(key, ItemDetails(link.to_id, None, None))
                items[key] = TraceItem(
                    type=link.to_type,
                    id=link.to_id,
                    **shown._asdict(),
                    depth=depth,
                    links=[],
                )
            proof = evidence.get(link.relationship_id, [])
            items[key].links.append(_describe(link, proof))

        review = self._requirements.latest_review(project_id, requirement_id)
        return Trace(
            requirement=RequirementDetails.model_validate(requirement),
            latest_review=Review.from_row(review, requirement) if review else None,
            items=sorted(items.values(), key=lambda i: (i.depth, i.type, i.id)),
        )


def _describe(link: Relationship, proof: list[RelationshipEvidence]) -> LinkDetails:
    details = LinkDetails.model_validate(link)
    details.evidence = [EvidenceText.model_validate(row) for row in proof]
    return details
