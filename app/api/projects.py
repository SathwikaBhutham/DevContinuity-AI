"""Web addresses for project management."""

from fastapi import APIRouter, HTTPException
from sqlalchemy.orm import Session

from app.api.dependencies import DatabaseSession
from app.database.models import Project, ImportRun
from sqlalchemy import select, desc

router = APIRouter(prefix="/api/projects")


@router.get("")
def list_projects(session: DatabaseSession) -> list[dict]:
    """List all projects in the system.

    Returns a list of projects with basic information.
    """
    projects = session.scalars(
        select(Project).order_by(Project.created_at.desc())
    ).all()

    result = []
    for project in projects:
        # Get latest import run for this project
        latest_run = session.scalars(
            select(ImportRun)
            .where(ImportRun.project_id == project.project_id)
            .order_by(desc(ImportRun.run_id))
        ).first()

        result.append({
            "project_id": project.project_id,
            "name": project.project_id,  # Use project_id as name for now
            "description": f"Project {project.project_id}",
            "created_at": project.created_at.isoformat() if project.created_at else None,
            "last_sync": latest_run.finished_at.isoformat() if latest_run and latest_run.finished_at else None,
        })

    return result


@router.get("/{project_id}")
def get_project(project_id: str, session: DatabaseSession) -> dict:
    """Get project details.

    Args:
        project_id: The project ID

    Returns:
        Project information including latest sync status
    """
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found")

    # Get latest import run
    latest_run = session.scalars(
        select(ImportRun)
        .where(ImportRun.project_id == project_id)
        .order_by(desc(ImportRun.run_id))
    ).first()

    return {
        "project_id": project.project_id,
        "name": project.project_id,
        "description": f"Project {project.project_id}",
        "created_at": project.created_at.isoformat() if project.created_at else None,
        "updated_at": project.created_at.isoformat() if project.created_at else None,
        "last_sync": latest_run.finished_at.isoformat() if latest_run and latest_run.finished_at else None,
        "last_sync_status": latest_run.status if latest_run else "unknown",
    }


@router.get("/{project_id}/health")
def get_project_health(project_id: str, session: DatabaseSession) -> dict:
    """Get project health status.

    Args:
        project_id: The project ID

    Returns:
        Health status (database connection, last sync, etc.)
    """
    project = session.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found")

    # Get latest import run
    latest_run = session.scalars(
        select(ImportRun)
        .where(ImportRun.project_id == project_id)
        .order_by(desc(ImportRun.run_id))
    ).first()

    return {
        "database": "ok",
        "project_id": project_id,
        "last_sync": latest_run.finished_at.isoformat() if latest_run and latest_run.finished_at else None,
        "last_sync_status": latest_run.status if latest_run else "never",
    }
