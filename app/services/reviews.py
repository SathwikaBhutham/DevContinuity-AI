"""Record people's decisions about requirements and links."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints
from sqlalchemy.orm import Session

from app.database.models import RequirementReview
from app.database.repositories.requirements import RequirementRepository
from app.database.repositories.reviews import ReviewRepository
from app.services.traceability import FromDatabase, NotFoundError, Review

Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]
Comment = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)
]


class RuleError(ValueError):
    """The request breaks a rule of the platform."""


class NewReview(BaseModel):
    decision: Literal["completed", "not_completed"]
    reviewed_by: Name
    comment: Comment | None = None


class LinkDecision(BaseModel):
    status: Literal["verified", "rejected", "unverified"]
    decided_by: Name


class DecidedLink(FromDatabase):
    relationship_id: int
    from_type: str
    from_id: str
    relationship_type: str
    to_type: str
    to_id: str
    verification_status: str
    verified_by: str | None
    verified_at: datetime | None


class ReviewService:
    """Check the rules, then save the decision."""

    def __init__(self, session: Session) -> None:
        self._requirements = RequirementRepository(session)
        self._reviews = ReviewRepository(session)

    def review_requirement(
        self, project_id: str, requirement_id: str, new: NewReview
    ) -> Review:
        """Save a person's review of a requirement."""
        requirement = self._requirements.get(project_id, requirement_id)
        if requirement is None:
            raise NotFoundError(f"{requirement_id} was not found in {project_id}.")

        has_evidence = requirement.evidence_status == "evidence_complete"
        if new.decision == "completed" and not has_evidence and not new.comment:
            raise RuleError(
                f"The evidence for {requirement_id} is {requirement.evidence_status}. "
                "Add a comment that explains why it is completed."
            )
        saved = self._reviews.add_review(
            RequirementReview(
                project_id=project_id, requirement_id=requirement_id, **new.model_dump()
            )
        )
        return Review.from_row(saved, requirement)

    def decide_link(
        self, project_id: str, relationship_id: int, decision: LinkDecision
    ) -> DecidedLink:
        """Confirm a link, reject it, or undo an earlier decision."""
        undo = decision.status == "unverified"
        link = self._reviews.decide_link(
            project_id,
            relationship_id,
            decision.status,
            None if undo else decision.decided_by,
        )
        if link is None:
            raise NotFoundError(
                f"Link {relationship_id} was not found in {project_id}."
            )
        return DecidedLink.model_validate(link)
