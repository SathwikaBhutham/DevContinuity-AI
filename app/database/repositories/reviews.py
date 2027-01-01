"""Save what people decided."""

from sqlalchemy import func, update
from sqlalchemy.orm import Session

from app.database.models import Relationship, RequirementReview


class ReviewRepository:
    """Write decisions inside the caller's transaction."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def add_review(self, review: RequirementReview) -> RequirementReview:
        """Add a review. Earlier reviews stay as history."""
        self._session.add(review)
        self._session.flush()
        self._session.refresh(review)
        return review

    def decide_link(
        self, project_id: str, relationship_id: int, status: str, person: str | None
    ) -> Relationship | None:
        """Save a decision about a link, or return None if there is no such link."""
        statement = (
            update(Relationship)
            .where(
                Relationship.project_id == project_id,
                Relationship.relationship_id == relationship_id,
                Relationship.removed_at.is_(None),
            )
            .values(
                verification_status=status,
                verified_by=person,
                verified_at=func.now() if person else None,
                updated_at=func.now(),
            )
            .returning(Relationship)
            .execution_options(populate_existing=True)
        )
        return self._session.scalars(statement).one_or_none()
