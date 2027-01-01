"""API endpoints for handover reports and knowledge continuity."""

from datetime import datetime
from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from app.api.dependencies import Handover
from app.services.handover import KnowledgeItem

router = APIRouter(prefix="/api/projects/{project_id}")


class KnowledgeItemResponse(BaseModel):
    """A piece of knowledge captured in the system."""

    item_id: str
    item_type: str
    title: str | None = None
    description: str
    evidence_count: int
    last_updated: datetime | None = None
    contributors: list[str] = Field(default_factory=list)

    @classmethod
    def from_model(cls, item: KnowledgeItem) -> "KnowledgeItemResponse":
        """Convert service model to API response."""
        return cls(
            item_id=item.item_id,
            item_type=item.item_type,
            title=item.title,
            description=item.description,
            evidence_count=item.evidence_count,
            last_updated=item.last_updated,
            contributors=item.contributors,
        )


class HandoverReportResponse(BaseModel):
    """A comprehensive handover report."""

    report_id: str
    project_id: str
    title: str
    created_at: datetime
    period_start: datetime | None = None
    period_end: datetime | None = None
    summary: str
    completed_items: list[KnowledgeItemResponse] = Field(default_factory=list)
    in_progress_items: list[KnowledgeItemResponse] = Field(default_factory=list)
    open_issues: list[KnowledgeItemResponse] = Field(default_factory=list)
    lessons_learned: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    contributors: list[tuple[str, int]] = Field(default_factory=list)
    total_changes: int
    total_additions: int
    total_deletions: int


@router.get("/handover")
async def get_project_handover(
    project_id: str,
    service: Handover,
    days_back: int = Query(90, ge=1, le=365),
) -> HandoverReportResponse:
    """Generate a comprehensive handover report for the project."""
    report = service.generate_handover_report(project_id, days_back=days_back)

    return HandoverReportResponse(
        report_id=report.report_id,
        project_id=report.project_id,
        title=report.title,
        created_at=report.created_at,
        period_start=report.period_start,
        period_end=report.period_end,
        summary=report.summary,
        completed_items=[KnowledgeItemResponse.from_model(i) for i in report.completed_items],
        in_progress_items=[KnowledgeItemResponse.from_model(i) for i in report.in_progress_items],
        open_issues=[KnowledgeItemResponse.from_model(i) for i in report.open_issues],
        lessons_learned=report.lessons_learned,
        recommendations=report.recommendations,
        contributors=report.contributors,
        total_changes=report.total_changes,
        total_additions=report.total_additions,
        total_deletions=report.total_deletions,
    )


@router.get("/handover/areas/{file_path}")
async def get_area_handover(
    project_id: str,
    file_path: str,
    service: Handover,
    days_back: int = Query(90, ge=1, le=365),
) -> HandoverReportResponse:
    """Generate a handover report for a specific code area."""
    report = service.generate_area_handover(
        project_id, file_path=file_path, days_back=days_back
    )

    return HandoverReportResponse(
        report_id=report.report_id,
        project_id=report.project_id,
        title=report.title,
        created_at=report.created_at,
        period_start=report.period_start,
        period_end=report.period_end,
        summary=report.summary,
        completed_items=[KnowledgeItemResponse.from_model(i) for i in report.completed_items],
        in_progress_items=[KnowledgeItemResponse.from_model(i) for i in report.in_progress_items],
        open_issues=[KnowledgeItemResponse.from_model(i) for i in report.open_issues],
        lessons_learned=report.lessons_learned,
        recommendations=report.recommendations,
        contributors=report.contributors,
        total_changes=report.total_changes,
        total_additions=report.total_additions,
        total_deletions=report.total_deletions,
    )


@router.get("/handover/summary")
async def get_handover_summary(
    project_id: str,
    service: Handover,
    days_back: int = Query(90, ge=1, le=365),
) -> dict:
    """Get a concise summary of project knowledge."""
    report = service.generate_handover_report(project_id, days_back=days_back)

    return {
        "project_id": project_id,
        "report_id": report.report_id,
        "generated_at": report.created_at,
        "period_days": days_back,
        "summary": report.summary,
        "completion_rate": f"{len(report.completed_items) / (len(report.completed_items) + len(report.in_progress_items) + len(report.open_issues)) * 100:.1f}%" if (len(report.completed_items) + len(report.in_progress_items) + len(report.open_issues)) > 0 else "0%",
        "total_completed": len(report.completed_items),
        "total_in_progress": len(report.in_progress_items),
        "total_open": len(report.open_issues),
        "top_contributors": report.contributors[:5],
        "code_changes": {
            "total_commits": report.total_changes,
            "additions": report.total_additions,
            "deletions": report.total_deletions,
        },
        "key_lessons": report.lessons_learned[:3],
        "recommendations": report.recommendations[:3],
    }
