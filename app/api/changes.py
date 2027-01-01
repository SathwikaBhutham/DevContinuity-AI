"""API endpoints for code change intelligence."""

from datetime import datetime
from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from app.api.dependencies import Changes
from app.services.change_intelligence import CommitChange, CommitStats, FileChangePattern

router = APIRouter(prefix="/api/projects/{project_id}")


class CommitChangeResponse(BaseModel):
    """A code change with context."""

    commit_id: str
    title: str
    description: str | None = None
    author_name: str
    authored_at: datetime
    additions: int
    deletions: int
    is_merge: bool
    files_changed: int
    linked_requirement_ids: list[str] = Field(default_factory=list)
    linked_decision_ids: list[str] = Field(default_factory=list)
    reason_evidence: str | None = None

    @classmethod
    def from_model(cls, change: CommitChange) -> "CommitChangeResponse":
        """Convert service model to API response."""
        return cls(
            commit_id=change.commit_id,
            title=change.title,
            description=change.description,
            author_name=change.author_name,
            authored_at=change.authored_at,
            additions=change.additions,
            deletions=change.deletions,
            is_merge=change.is_merge,
            files_changed=change.files_changed,
            linked_requirement_ids=change.linked_requirement_ids,
            linked_decision_ids=change.linked_decision_ids,
            reason_evidence=change.reason_evidence,
        )


class ChangeHistoryResponse(BaseModel):
    """Changes for a requirement or time period."""

    item_id: str
    item_type: str
    total_changes: int
    first_change_at: datetime | None = None
    last_change_at: datetime | None = None
    total_additions: int
    total_deletions: int
    changes: list[CommitChangeResponse] = Field(default_factory=list)


@router.get("/requirements/{requirement_id}/changes")
async def get_requirement_changes(
    project_id: str,
    requirement_id: str,
    service: Changes,
) -> ChangeHistoryResponse:
    """Get all commits linked to a requirement."""
    history = service.changes_for_requirement(project_id, requirement_id)

    return ChangeHistoryResponse(
        item_id=history.item_id,
        item_type=history.item_type,
        total_changes=history.total_changes,
        first_change_at=history.first_change_at,
        last_change_at=history.last_change_at,
        total_additions=history.total_additions,
        total_deletions=history.total_deletions,
        changes=[CommitChangeResponse.from_model(c) for c in history.changes],
    )


@router.get("/changes/unlinked")
async def get_unlinked_changes(
    project_id: str,
    service: Changes,
    limit: int = Query(50, ge=1, le=500),
) -> dict:
    """Get commits without documented reasons (not linked to requirements or decisions)."""
    changes = service.unlinked_changes(project_id, limit=limit)

    return {
        "project_id": project_id,
        "total_unlinked": len(changes),
        "changes": [CommitChangeResponse.from_model(c) for c in changes],
    }


@router.get("/files/{file_path}/changes")
async def get_file_changes(
    project_id: str,
    file_path: str,
    service: Changes,
) -> list[CommitChangeResponse]:
    """Get all commits that modified a specific file."""
    changes = service.changes_by_file(project_id, file_path)
    return [CommitChangeResponse.from_model(c) for c in changes]


class CommitStatsResponse(BaseModel):
    """Statistics about commits in a project."""

    total_commits: int
    total_unlinked: int
    total_additions: int
    total_deletions: int
    average_change_size: float
    most_active_files: list[tuple[str, int]] = Field(default_factory=list)
    top_authors: list[tuple[str, int]] = Field(default_factory=list)

    @classmethod
    def from_model(cls, stats: CommitStats) -> "CommitStatsResponse":
        """Convert service model to API response."""
        return cls(
            total_commits=stats.total_commits,
            total_unlinked=stats.total_unlinked,
            total_additions=stats.total_additions,
            total_deletions=stats.total_deletions,
            average_change_size=stats.average_change_size,
            most_active_files=stats.most_active_files,
            top_authors=stats.top_authors,
        )


@router.get("/changes/stats")
async def get_project_stats(
    project_id: str,
    service: Changes,
) -> CommitStatsResponse:
    """Get overall statistics about commits in a project."""
    stats = service.project_stats(project_id)
    return CommitStatsResponse.from_model(stats)


@router.get("/changes/significant")
async def get_significant_changes(
    project_id: str,
    service: Changes,
    min_additions: int = Query(100, ge=1),
) -> list[CommitChangeResponse]:
    """Find commits with significant changes (large additions)."""
    changes = service.significant_changes(project_id, min_additions=min_additions)
    return [CommitChangeResponse.from_model(c) for c in changes]


class FilePatternResponse(BaseModel):
    """Pattern of changes in a file."""

    file_path: str
    change_count: int
    total_additions: int
    total_deletions: int
    last_changed: datetime | None = None
    authors: list[str] = Field(default_factory=list)

    @classmethod
    def from_model(cls, pattern: FileChangePattern) -> "FilePatternResponse":
        """Convert service model to API response."""
        return cls(
            file_path=pattern.file_path,
            change_count=pattern.change_count,
            total_additions=pattern.total_additions,
            total_deletions=pattern.total_deletions,
            last_changed=pattern.last_changed,
            authors=pattern.authors,
        )


@router.get("/files/patterns")
async def get_file_patterns(
    project_id: str,
    service: Changes,
) -> list[FilePatternResponse]:
    """Analyze change patterns across files in the project."""
    patterns = service.analyze_file_patterns(project_id)
    return [FilePatternResponse.from_model(p) for p in patterns]


@router.get("/files/unstable")
async def get_unstable_areas(
    project_id: str,
    service: Changes,
    min_changes: int = Query(10, ge=1),
) -> list[FilePatternResponse]:
    """Find files that are changed frequently (high churn = unstable areas)."""
    patterns = service.unstable_areas(project_id, min_changes=min_changes)
    return [FilePatternResponse.from_model(p) for p in patterns]
