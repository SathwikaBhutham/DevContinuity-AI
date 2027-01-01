"""Web address for the history of data loads."""

from typing import Annotated

from fastapi import APIRouter, Query

from app.api.dependencies import Runs
from app.services.runs import Run

router = APIRouter(prefix="/api/projects/{project_id}")


@router.get("/runs")
def list_runs(
    project_id: str, service: Runs, limit: Annotated[int, Query(ge=1, le=100)] = 20
) -> list[Run]:
    """Show the latest data loads, newest first."""
    return service.latest(project_id, limit)
