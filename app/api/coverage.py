"""Web addresses for requirement coverage and traceability intelligence."""

from pydantic import BaseModel, ConfigDict, Field
from fastapi import APIRouter

from app.api.dependencies import Coverage, DatabaseSession, Suggestions
from app.database.connection import session_scope

router = APIRouter(prefix="/api/projects/{project_id}")


class CoverageIndicatorResponse(BaseModel):
    """Status of one type of coverage."""

    status: str = Field(..., description="found, incomplete, or missing")
    count: int = Field(..., description="Number of items found")
    details: str = Field(..., description="Human-readable summary")


class RequirementCoverageResponse(BaseModel):
    """Complete coverage analysis for one requirement."""

    requirement_id: str
    title: str
    priority: str
    evidence_status: str
    implementation: CoverageIndicatorResponse
    testing: CoverageIndicatorResponse
    criteria: CoverageIndicatorResponse
    verification: CoverageIndicatorResponse
    latest_review: str | None = Field(None, description="completed or not_completed")
    next_action: str = Field(..., description="Recommended next step")

    model_config = ConfigDict(from_attributes=True)


class SuggestedLinkResponse(BaseModel):
    """A proposed relationship between two items."""

    from_type: str
    from_id: str
    relationship_type: str
    to_type: str
    to_id: str
    to_title: str
    reason: str = Field(..., description="Why this link is suggested")
    confidence: float = Field(..., ge=0, le=1, description="Confidence 0.0 to 1.0")

    model_config = ConfigDict(from_attributes=True)


@router.get("/coverage", response_model=list[RequirementCoverageResponse])
def get_coverage_report(
    project_id: str, service: Coverage
) -> list[RequirementCoverageResponse]:
    """Get implementation, test, and criteria coverage for all requirements.

    Returns a complete coverage analysis for each requirement, including:
    - Implementation coverage (commits/PRs linked)
    - Test coverage (test cases/results linked)
    - Acceptance criteria verification status
    - Evidence verification status
    - Recommended next action
    """
    coverage_data = service.project_coverage(project_id)

    return [
        RequirementCoverageResponse(
            requirement_id=c.requirement_id,
            title=c.title,
            priority=c.priority,
            evidence_status=c.evidence_status,
            implementation=CoverageIndicatorResponse(
                status=c.implementation.status,
                count=c.implementation.count,
                details=c.implementation.details,
            ),
            testing=CoverageIndicatorResponse(
                status=c.testing.status,
                count=c.testing.count,
                details=c.testing.details,
            ),
            criteria=CoverageIndicatorResponse(
                status=c.criteria.status,
                count=c.criteria.count,
                details=c.criteria.details,
            ),
            verification=CoverageIndicatorResponse(
                status=c.verification.status,
                count=c.verification.count,
                details=c.verification.details,
            ),
            latest_review=c.latest_review,
            next_action=c.next_action,
        )
        for c in coverage_data
    ]


@router.get(
    "/requirements/{requirement_id}/suggestions",
    response_model=list[SuggestedLinkResponse],
)
def get_requirement_suggestions(
    project_id: str, requirement_id: str, service: Suggestions
) -> list[SuggestedLinkResponse]:
    """Get suggested links for a requirement without documented evidence.

    Returns proposed relationships found by:
    - Matching requirement ID in commit messages and task descriptions
    - Semantic similarity (Module 7)

    Only suggests for requirements without documented links.
    """
    suggestions = service.suggest_for_requirement(project_id, requirement_id)

    return [
        SuggestedLinkResponse(
            from_type=s.from_type,
            from_id=s.from_id,
            relationship_type=s.relationship_type,
            to_type=s.to_type,
            to_id=s.to_id,
            to_title=s.to_title,
            reason=s.reason,
            confidence=s.confidence,
        )
        for s in suggestions
    ]


@router.post("/suggest-links")
def auto_suggest_high_confidence(
    project_id: str, service: Suggestions, confidence_threshold: float = 0.90
) -> dict[str, int]:
    """Auto-create suggested links above the confidence threshold.

    Only creates relationships for requirements without documented links.
    Returns the number of links created.
    """
    count = service.auto_accept_high_confidence(project_id, confidence_threshold)
    return {"created": count}
