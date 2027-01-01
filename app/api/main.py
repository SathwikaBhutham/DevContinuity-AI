"""The web application."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError

from app.api import assistant, changes, coverage, duplicates, handover, projects, requirements, reviews, runs
from app.database.connection import check_connection
from app.services.reviews import RuleError
from app.services.traceability import NotFoundError

app = FastAPI(title="DevContinuity AI", version="0.9.0-dev")
app.include_router(projects.router)
app.include_router(coverage.router)
app.include_router(changes.router)
app.include_router(duplicates.router)
app.include_router(handover.router)
app.include_router(assistant.router)
app.include_router(requirements.router)
app.include_router(reviews.router)
app.include_router(runs.router)


@app.exception_handler(NotFoundError)
def not_found(_: Request, error: NotFoundError) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=404)


@app.exception_handler(RuleError)
def rule_broken(_: Request, error: RuleError) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=409)


@app.get("/health/live")
def live() -> dict[str, str]:
    """The program is running."""
    return {"status": "ok"}


@app.get("/health/ready")
def ready() -> JSONResponse:
    """The program can reach its database."""
    try:
        check_connection()
    except OperationalError:
        return JSONResponse({"status": "database unavailable"}, status_code=503)
    return JSONResponse({"status": "ok"})
