"""Queries about acceptance criteria checks."""

from datetime import datetime
from typing import NamedTuple

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import AcceptanceCriteriaCheck


class CriteriaCheckRecord(NamedTuple):
    """One criterion check and its history."""

    criterion_index: int
    criterion_text: str
    latest_decision: str
    latest_evidence: str | None
    checked_by: str
    checked_at: datetime
    outdated: bool


class CriteriaRepository:
    """Queries about acceptance criteria checks."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_latest_checks(
        self, project_id: str, requirement_id: str
    ) -> list[CriteriaCheckRecord]:
        """Return the latest check for each acceptance criterion."""
        query = select(AcceptanceCriteriaCheck).where(
            AcceptanceCriteriaCheck.project_id == project_id,
            AcceptanceCriteriaCheck.requirement_id == requirement_id,
        )
        checks = list(self._session.scalars(query))

        # Group by criterion_index and keep the latest
        latest: dict[int, AcceptanceCriteriaCheck] = {}
        for check in checks:
            idx = check.criterion_index
            if idx not in latest or check.checked_at > latest[idx].checked_at:
                latest[idx] = check

        return [
            CriteriaCheckRecord(
                criterion_index=check.criterion_index,
                criterion_text=check.criterion_text,
                latest_decision=check.decision,
                latest_evidence=check.evidence,
                checked_by=check.checked_by,
                checked_at=check.checked_at,
                outdated=bool(check.outdated_at),
            )
            for check in sorted(latest.values(), key=lambda c: c.criterion_index)
        ]

    def add_check(
        self,
        project_id: str,
        requirement_id: str,
        criterion_index: int,
        criterion_text: str,
        decision: str,
        evidence: str | None,
        checked_by: str,
    ) -> AcceptanceCriteriaCheck:
        """Record a criterion verification."""
        check = AcceptanceCriteriaCheck(
            project_id=project_id,
            requirement_id=requirement_id,
            criterion_index=criterion_index,
            criterion_text=criterion_text,
            decision=decision,
            evidence=evidence,
            checked_by=checked_by,
        )
        self._session.add(check)
        return check

    def mark_outdated(
        self, project_id: str, requirement_id: str
    ) -> int:
        """Mark all checks for this requirement as outdated. Return count."""
        checks = self._session.scalars(
            select(AcceptanceCriteriaCheck).where(
                AcceptanceCriteriaCheck.project_id == project_id,
                AcceptanceCriteriaCheck.requirement_id == requirement_id,
                AcceptanceCriteriaCheck.outdated_at.is_(None),
            )
        )
        count = 0
        for check in checks:
            check.outdated_at = datetime.now()
            count += 1
        return count
