"""Analyze requirement coverage: implementation, tests, criteria and evidence."""

from collections.abc import Collection
from datetime import datetime
from typing import NamedTuple

from sqlalchemy import and_, select, text
from sqlalchemy.orm import Session

from app.database.models import (
    Commit,
    Relationship,
    Requirement,
    RequirementReview,
)
from app.database.repositories.criteria import CriteriaRepository
from app.database.repositories.findings import FindingsRepository


class CoverageIndicator(NamedTuple):
    """Status of one type of coverage."""

    status: str  # "found", "incomplete", "missing"
    count: int
    details: str  # Human-readable summary


class RequirementCoverage(NamedTuple):
    """Complete coverage analysis for one requirement."""

    requirement_id: str
    title: str
    priority: str
    evidence_status: str
    implementation: CoverageIndicator
    testing: CoverageIndicator
    criteria: CoverageIndicator
    verification: CoverageIndicator
    latest_review: str | None
    next_action: str


class CoverageService:
    """Analyze what is and isn't covered for each requirement."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._criteria = CriteriaRepository(session)
        self._findings = FindingsRepository(session)

    def project_coverage(self, project_id: str) -> list[RequirementCoverage]:
        """Return coverage analysis for all requirements in a project."""
        requirements = self._session.scalars(
            select(Requirement).where(
                Requirement.project_id == project_id,
                Requirement.removed_at.is_(None),
            )
        )
        return [self.requirement_coverage(project_id, req) for req in requirements]

    def requirement_coverage(
        self, project_id: str, requirement: Requirement
    ) -> RequirementCoverage:
        """Analyze one requirement's implementation, test and criteria coverage."""
        requirement_id = requirement.requirement_id

        # Count linked commits and PRs
        impl_links = self._count_links(
            project_id, requirement_id, from_types=["commit", "pull_request"]
        )
        implementation = self._score_implementation(impl_links)

        # Count linked test items
        test_links = self._count_links(
            project_id, requirement_id, to_types=["test_case", "test_result"]
        )
        testing = self._score_testing(test_links)

        # Check acceptance criteria
        criteria_checks = self._criteria.get_latest_checks(project_id, requirement_id)
        criteria = self._score_criteria(requirement, criteria_checks)

        # Check verification status of links
        verification = self._score_verification(project_id, requirement_id)

        # Get latest review
        latest_review_row = self._session.scalars(
            select(RequirementReview).where(
                RequirementReview.project_id == project_id,
                RequirementReview.requirement_id == requirement_id,
            )
        ).first()
        latest_review = (
            latest_review_row.decision if latest_review_row else None
        )

        # Determine next action
        next_action = self._next_action(
            requirement, implementation, testing, criteria, verification, latest_review
        )

        return RequirementCoverage(
            requirement_id=requirement_id,
            title=requirement.title,
            priority=requirement.priority,
            evidence_status=requirement.evidence_status,
            implementation=implementation,
            testing=testing,
            criteria=criteria,
            verification=verification,
            latest_review=latest_review,
            next_action=next_action,
        )

    def _count_links(
        self,
        project_id: str,
        requirement_id: str,
        from_types: list[str] | None = None,
        to_types: list[str] | None = None,
    ) -> int:
        """Count relationships matching the criteria."""
        query = select(Relationship).where(
            Relationship.project_id == project_id,
            Relationship.from_id == requirement_id,
            Relationship.removed_at.is_(None),
            Relationship.verification_status != "rejected",
        )
        if from_types:
            query = query.where(Relationship.from_type.in_(from_types))
        if to_types:
            query = query.where(Relationship.to_type.in_(to_types))
        return len(list(self._session.scalars(query)))

    def _score_implementation(self, commit_pr_count: int) -> CoverageIndicator:
        """Score implementation evidence."""
        if commit_pr_count >= 1:
            return CoverageIndicator(
                status="found",
                count=commit_pr_count,
                details=f"{commit_pr_count} commit(s)/PR(s) linked",
            )
        return CoverageIndicator(
            status="missing",
            count=0,
            details="No implementation linked",
        )

    def _score_testing(self, test_count: int) -> CoverageIndicator:
        """Score test evidence."""
        if test_count >= 1:
            return CoverageIndicator(
                status="found",
                count=test_count,
                details=f"{test_count} test(s) linked",
            )
        return CoverageIndicator(
            status="missing",
            count=0,
            details="No test linked",
        )

    def _score_criteria(
        self, requirement: Requirement, checks
    ) -> CoverageIndicator:
        """Score acceptance criteria verification."""
        total = len(requirement.acceptance_criteria)
        if total == 0:
            return CoverageIndicator(
                status="found", count=0, details="No criteria defined"
            )

        met_count = sum(1 for check in checks if check.latest_decision == "met")
        outdated_count = sum(1 for check in checks if check.outdated)

        if outdated_count > 0:
            status = "incomplete"
            details = f"{met_count}/{total} verified (some outdated)"
        elif met_count == total:
            status = "found"
            details = f"{total}/{total} criteria verified"
        elif met_count > 0:
            status = "incomplete"
            details = f"{met_count}/{total} criteria verified"
        else:
            status = "missing"
            details = f"{total} criteria not yet checked"

        return CoverageIndicator(status=status, count=met_count, details=details)

    def _score_verification(self, project_id: str, requirement_id: str) -> CoverageIndicator:
        """Score verification status of linked items."""
        verified = self._session.scalar(
            text("""
                SELECT COUNT(*)
                FROM core.relationships
                WHERE project_id = :project_id
                  AND from_id = :requirement_id
                  AND verification_status = 'verified'
                  AND removed_at IS NULL
            """),
            {"project_id": project_id, "requirement_id": requirement_id},
        )
        unverified = self._session.scalar(
            text("""
                SELECT COUNT(*)
                FROM core.relationships
                WHERE project_id = :project_id
                  AND from_id = :requirement_id
                  AND verification_status = 'unverified'
                  AND removed_at IS NULL
            """),
            {"project_id": project_id, "requirement_id": requirement_id},
        )

        total = verified + unverified
        if total == 0:
            return CoverageIndicator(
                status="missing", count=0, details="No links created yet"
            )
        if unverified == 0:
            return CoverageIndicator(
                status="found",
                count=verified,
                details=f"All {verified} link(s) verified",
            )
        return CoverageIndicator(
            status="incomplete",
            count=verified,
            details=f"{verified}/{total} link(s) verified",
        )

    def _next_action(
        self,
        requirement: Requirement,
        implementation: CoverageIndicator,
        testing: CoverageIndicator,
        criteria: CoverageIndicator,
        verification: CoverageIndicator,
        latest_review: str | None,
    ) -> str:
        """Recommend the next action for this requirement."""
        # If already completed, nothing needed
        if latest_review == "completed":
            return "Complete"

        # Implementation missing
        if implementation.status == "missing":
            return "Link implementation (commit/PR)"

        # Testing missing
        if testing.status == "missing":
            return "Link test cases or results"

        # Criteria not checked
        if criteria.status == "missing":
            return "Verify acceptance criteria"

        # Criteria outdated
        if criteria.status == "incomplete" and "outdated" in criteria.details:
            return "Review outdated criterion checks"

        # Some links unverified
        if verification.status == "incomplete":
            return "Verify linked items"

        # All evidence present, needs review
        if (
            implementation.status == "found"
            and testing.status == "found"
            and criteria.status == "found"
        ):
            return "Mark requirement as complete"

        return "Review and update evidence"
