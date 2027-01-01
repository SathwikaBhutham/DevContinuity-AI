"""Objects that FastAPI creates for each request."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.database.connection import session_scope
from app.services.ai_assistant import AIAssistantService
from app.services.change_intelligence import ChangeIntelligenceService
from app.services.coverage import CoverageService
from app.services.duplicate_detection import DuplicateDetectionService
from app.services.handover import HandoverService
from app.services.reviews import ReviewService
from app.services.runs import RunService
from app.services.suggestions import SuggestionsService
from app.services.traceability import TraceabilityService


def get_session() -> Iterator[Session]:
    """Open one transaction per request."""
    with session_scope() as session:
        yield session


# "function" saves the changes before the answer is sent, so a failed save
# can never be reported as a success.
DatabaseSession = Annotated[Session, Depends(get_session, scope="function")]


def get_traceability(session: DatabaseSession) -> TraceabilityService:
    return TraceabilityService(session)


def get_reviews(session: DatabaseSession) -> ReviewService:
    return ReviewService(session)


def get_runs(session: DatabaseSession) -> RunService:
    return RunService(session)


def get_coverage(session: DatabaseSession) -> CoverageService:
    return CoverageService(session)


def get_suggestions(session: DatabaseSession) -> SuggestionsService:
    return SuggestionsService(session)


def get_changes(session: DatabaseSession) -> ChangeIntelligenceService:
    return ChangeIntelligenceService(session)


def get_duplicates(session: DatabaseSession) -> DuplicateDetectionService:
    return DuplicateDetectionService(session)


def get_handover(session: DatabaseSession) -> HandoverService:
    return HandoverService(session)


def get_ai_assistant(session: DatabaseSession) -> AIAssistantService:
    return AIAssistantService(session)


Traceability = Annotated[TraceabilityService, Depends(get_traceability)]
Reviews = Annotated[ReviewService, Depends(get_reviews)]
Runs = Annotated[RunService, Depends(get_runs)]
Coverage = Annotated[CoverageService, Depends(get_coverage)]
Suggestions = Annotated[SuggestionsService, Depends(get_suggestions)]
Changes = Annotated[ChangeIntelligenceService, Depends(get_changes)]
Duplicates = Annotated[DuplicateDetectionService, Depends(get_duplicates)]
Handover = Annotated[HandoverService, Depends(get_handover)]
AIAssistant = Annotated[AIAssistantService, Depends(get_ai_assistant)]
