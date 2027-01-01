"""Queries about missing evidence findings."""

from datetime import datetime
from typing import NamedTuple

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import MissingEvidenceFinding


class FindingRecord(NamedTuple):
    """One missing evidence finding."""

    finding_id: int
    finding_type: str
    description: str
    severity: str
    detected_at: datetime
    resolved: bool


class FindingsRepository:
    """Queries about missing evidence findings."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_unresolved(
        self, project_id: str, requirement_id: str
    ) -> list[FindingRecord]:
        """Return unresolved findings for a requirement."""
        query = select(MissingEvidenceFinding).where(
            MissingEvidenceFinding.project_id == project_id,
            MissingEvidenceFinding.requirement_id == requirement_id,
            MissingEvidenceFinding.resolved_at.is_(None),
        )
        findings = list(self._session.scalars(query))
        return [
            FindingRecord(
                finding_id=f.finding_id,
                finding_type=f.finding_type,
                description=f.description,
                severity=f.severity,
                detected_at=f.detected_at,
                resolved=False,
            )
            for f in findings
        ]

    def get_all(self, project_id: str, requirement_id: str) -> list[FindingRecord]:
        """Return all findings (resolved and unresolved) for a requirement."""
        query = select(MissingEvidenceFinding).where(
            MissingEvidenceFinding.project_id == project_id,
            MissingEvidenceFinding.requirement_id == requirement_id,
        )
        findings = list(self._session.scalars(query))
        return [
            FindingRecord(
                finding_id=f.finding_id,
                finding_type=f.finding_type,
                description=f.description,
                severity=f.severity,
                detected_at=f.detected_at,
                resolved=bool(f.resolved_at),
            )
            for f in sorted(findings, key=lambda f: f.detected_at, reverse=True)
        ]

    def add_finding(
        self,
        project_id: str,
        requirement_id: str,
        finding_type: str,
        description: str,
        severity: str,
    ) -> MissingEvidenceFinding:
        """Record a finding if it doesn't already exist."""
        # Check if similar finding already exists
        existing = self._session.scalars(
            select(MissingEvidenceFinding).where(
                MissingEvidenceFinding.project_id == project_id,
                MissingEvidenceFinding.requirement_id == requirement_id,
                MissingEvidenceFinding.finding_type == finding_type,
                MissingEvidenceFinding.resolved_at.is_(None),
            )
        ).first()

        if existing:
            return existing

        finding = MissingEvidenceFinding(
            project_id=project_id,
            requirement_id=requirement_id,
            finding_type=finding_type,
            description=description,
            severity=severity,
        )
        self._session.add(finding)
        return finding

    def mark_resolved(self, finding_id: int) -> None:
        """Mark a finding as resolved."""
        finding = self._session.get(MissingEvidenceFinding, finding_id)
        if finding:
            finding.resolved_at = datetime.now()
