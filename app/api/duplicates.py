"""API endpoints for duplicate work detection."""

from datetime import datetime
from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from app.api.dependencies import Duplicates
from app.services.duplicate_detection import DuplicateMatch

router = APIRouter(prefix="/api/projects/{project_id}")


class DuplicateMatchResponse(BaseModel):
    """A potential duplicate work item."""

    query_id: str
    query_type: str
    query_title: str | None = None
    match_id: str
    match_type: str
    match_title: str | None = None
    similarity_score: float = Field(..., ge=0.0, le=1.0)
    reason: str

    @classmethod
    def from_model(cls, match: DuplicateMatch) -> "DuplicateMatchResponse":
        """Convert service model to API response."""
        return cls(
            query_id=match.query_id,
            query_type=match.query_type,
            query_title=match.query_title,
            match_id=match.match_id,
            match_type=match.match_type,
            match_title=match.match_title,
            similarity_score=match.similarity_score,
            reason=match.reason,
        )


class DuplicateGroupResponse(BaseModel):
    """A group of similar work items."""

    group_id: str
    items: list[tuple[str, str, str | None]]
    average_similarity: float
    created_at: datetime


@router.get("/requirements/{requirement_id}/duplicates")
async def find_requirement_duplicates(
    project_id: str,
    requirement_id: str,
    service: Duplicates,
    threshold: float = Query(0.6, ge=0.0, le=1.0),
) -> list[DuplicateMatchResponse]:
    """Find other requirements that might be duplicates."""
    matches = service.find_duplicates_for_requirement(
        project_id, requirement_id, threshold=threshold
    )
    return [DuplicateMatchResponse.from_model(m) for m in matches]


@router.get("/duplicates")
async def find_all_duplicates(
    project_id: str,
    service: Duplicates,
    threshold: float = Query(0.6, ge=0.0, le=1.0),
) -> dict:
    """Find all duplicate requirements in a project."""
    matches = service.find_all_duplicates_in_project(project_id, threshold=threshold)

    # Group duplicates
    groups = service.group_duplicates(matches)

    return {
        "project_id": project_id,
        "total_matches": len(matches),
        "total_groups": len(groups),
        "threshold": threshold,
        "matches": [DuplicateMatchResponse.from_model(m) for m in matches],
        "groups": [
            {
                "group_id": g.group_id,
                "items": g.items,
                "average_similarity": g.average_similarity,
            }
            for g in groups
        ],
    }


@router.get("/duplicates/stats")
async def get_duplicate_stats(
    project_id: str,
    service: Duplicates,
    threshold: float = Query(0.6, ge=0.0, le=1.0),
) -> dict:
    """Get statistics about duplicates in a project."""
    matches = service.find_all_duplicates_in_project(project_id, threshold=threshold)
    groups = service.group_duplicates(matches)

    # Calculate statistics
    high_confidence = len([m for m in matches if m.similarity_score >= 0.8])
    medium_confidence = len([m for m in matches if 0.7 <= m.similarity_score < 0.8])
    low_confidence = len([m for m in matches if threshold <= m.similarity_score < 0.7])

    return {
        "project_id": project_id,
        "total_duplicates": len(matches),
        "high_confidence": high_confidence,  # >= 0.8
        "medium_confidence": medium_confidence,  # 0.7-0.8
        "low_confidence": low_confidence,  # threshold-0.7
        "duplicate_groups": len(groups),
        "threshold": threshold,
    }
