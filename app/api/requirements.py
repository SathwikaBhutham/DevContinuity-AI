"""Web addresses for requirements."""

from typing import Literal

from fastapi import APIRouter

from app.api.dependencies import Traceability
from app.services.traceability import RequirementSummary, Trace

router = APIRouter(prefix="/api/projects/{project_id}/requirements")

EvidenceStatus = Literal[
    "not_started", "in_progress", "not_tested", "evidence_complete", "needs_review"
]


@router.get("")
def list_requirements(
    project_id: str, service: Traceability, status: EvidenceStatus | None = None
) -> list[RequirementSummary]:
    """List a project's requirements, optionally with one status."""
    return service.list_requirements(project_id, status)


@router.get("/{requirement_id}/trace")
def trace_requirement(
    project_id: str, requirement_id: str, service: Traceability
) -> Trace:
    """Show everything connected to one requirement, with evidence."""
    return service.trace(project_id, requirement_id)
