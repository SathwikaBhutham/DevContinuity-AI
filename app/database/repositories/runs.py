"""Save and read the history of data loads."""

from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.database.models import ImportRun


class RunRepository:
    """Record data loads inside the caller's transaction."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def start(self, project_id: str) -> int:
        """Record that a load has started and return its number."""
        run = ImportRun(project_id=project_id)
        self._session.add(run)
        self._session.flush()
        return run.run_id

    def succeed(self, run_id: int, changes: dict[str, Any]) -> None:
        self._finish(run_id, status="succeeded", changes=changes)

    def fail(self, run_id: int, error: str) -> None:
        self._finish(run_id, status="failed", error=error)

    def latest(self, project_id: str, limit: int) -> list[ImportRun]:
        """Return the newest loads first."""
        query = (
            select(ImportRun)
            .where(ImportRun.project_id == project_id)
            .order_by(ImportRun.run_id.desc())
            .limit(limit)
        )
        return list(self._session.scalars(query))

    def _finish(self, run_id: int, **values: Any) -> None:
        # clock_timestamp() is the real time. now() is when the transaction began.
        self._session.execute(
            update(ImportRun)
            .where(ImportRun.run_id == run_id)
            .values(finished_at=func.clock_timestamp(), **values)
        )
