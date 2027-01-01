"""Objects that FastAPI creates for each request."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.database.connection import session_scope
from app.services.traceability import TraceabilityService


def get_session() -> Iterator[Session]:
    """Open one transaction per request."""
    with session_scope() as session:
        yield session


def get_traceability(
    session: Annotated[Session, Depends(get_session)],
) -> TraceabilityService:
    return TraceabilityService(session)


Traceability = Annotated[TraceabilityService, Depends(get_traceability)]
