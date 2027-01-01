"""Show the history of data loads."""

from datetime import datetime

from pydantic import computed_field
from sqlalchemy.orm import Session

from app.database.repositories.runs import RunRepository
from app.services.traceability import FromDatabase


class TableChanges(FromDatabase):
    added: int
    updated: int
    removed: int


class Run(FromDatabase):
    run_id: int
    status: str
    started_at: datetime
    finished_at: datetime | None
    changes: dict[str, TableChanges] | None
    error: str | None

    @computed_field
    @property
    def seconds(self) -> float | None:
        """How long the load took."""
        if self.finished_at is None:
            return None
        return round((self.finished_at - self.started_at).total_seconds(), 2)


class RunService:
    def __init__(self, session: Session) -> None:
        self._runs = RunRepository(session)

    def latest(self, project_id: str, limit: int) -> list[Run]:
        rows = self._runs.latest(project_id, limit)
        return [Run.model_validate(row) for row in rows]
