"""Web addresses for recording people's decisions."""

from fastapi import APIRouter

from app.api.dependencies import Reviews
from app.services.reviews import DecidedLink, LinkDecision, NewReview
from app.services.traceability import Review

router = APIRouter(prefix="/api/projects/{project_id}")


@router.post("/requirements/{requirement_id}/reviews", status_code=201)
def review_requirement(
    project_id: str, requirement_id: str, review: NewReview, service: Reviews
) -> Review:
    """Record a person's review. Reviews are never changed or deleted."""
    return service.review_requirement(project_id, requirement_id, review)


@router.put("/links/{relationship_id}/verification")
def decide_link(
    project_id: str, relationship_id: int, decision: LinkDecision, service: Reviews
) -> DecidedLink:
    """Confirm or reject a link. Use "unverified" to undo a decision."""
    return service.decide_link(project_id, relationship_id, decision)
