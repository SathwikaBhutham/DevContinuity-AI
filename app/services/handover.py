"""Generate evidence-backed handover reports for developer transitions."""

from collections.abc import Collection
from datetime import datetime, timedelta
from typing import NamedTuple

from sqlalchemy import and_, select, desc, func
from sqlalchemy.orm import Session

from app.database.models import (
    Commit,
    Requirement,
    RequirementReview,
    Relationship,
    RelationshipEvidence,
    Developer,
)


class KnowledgeItem(NamedTuple):
    """A piece of knowledge captured in the system."""

    item_id: str
    item_type: str  # "requirement", "decision", "lesson_learned", "known_issue"
    title: str | None
    description: str
    evidence_count: int
    last_updated: datetime | None
    contributors: list[str]


class HandoverReport(NamedTuple):
    """A comprehensive handover report for a project or area."""

    report_id: str
    project_id: str
    title: str
    created_at: datetime
    period_start: datetime | None
    period_end: datetime | None
    summary: str
    completed_items: list[KnowledgeItem]
    in_progress_items: list[KnowledgeItem]
    open_issues: list[KnowledgeItem]
    lessons_learned: list[str]
    recommendations: list[str]
    contributors: list[tuple[str, int]]  # (name, commit_count)
    total_changes: int
    total_additions: int
    total_deletions: int


class DeveloperTransition(NamedTuple):
    """Record of a developer joining or leaving a project."""

    developer_id: str
    developer_name: str
    project_id: str
    transition_type: str  # "join", "leave"
    transition_date: datetime
    handover_from: str | None
    handover_to: str | None
    knowledge_items_touched: int


class HandoverService:
    """Generate handover reports for project knowledge continuity."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def generate_handover_report(
        self, project_id: str, days_back: int = 90
    ) -> HandoverReport:
        """Generate a comprehensive handover report."""
        cutoff_date = datetime.now() - timedelta(days=days_back)

        # Get completed requirements
        completed = self._session.scalars(
            select(Requirement).where(
                Requirement.project_id == project_id,
                Requirement.evidence_status == "evidence_complete",
                Requirement.removed_at.is_(None),
                Requirement.changed_on >= cutoff_date.date() if cutoff_date else True,
            )
        ).all()

        completed_items = [
            KnowledgeItem(
                item_id=req.requirement_id,
                item_type="requirement",
                title=req.title,
                description=req.description or "",
                evidence_count=self._count_requirement_evidence(project_id, req.requirement_id),
                last_updated=req.changed_on.replace(day=1).replace(month=1) if req.changed_on else None,
                contributors=self._get_requirement_contributors(project_id, req.requirement_id),
            )
            for req in completed
        ]

        # Get in-progress requirements
        in_progress = self._session.scalars(
            select(Requirement).where(
                Requirement.project_id == project_id,
                Requirement.evidence_status.in_(
                    ["in_progress", "needs_review"]
                ),
                Requirement.removed_at.is_(None),
            )
        ).all()

        in_progress_items = [
            KnowledgeItem(
                item_id=req.requirement_id,
                item_type="requirement",
                title=req.title,
                description=req.description or "",
                evidence_count=self._count_requirement_evidence(project_id, req.requirement_id),
                last_updated=req.changed_on.replace(day=1).replace(month=1) if req.changed_on else None,
                contributors=self._get_requirement_contributors(project_id, req.requirement_id),
            )
            for req in in_progress
        ]

        # Get open issues (not_tested, not_started)
        open_issues = self._session.scalars(
            select(Requirement).where(
                Requirement.project_id == project_id,
                Requirement.evidence_status.in_(["not_tested", "not_started"]),
                Requirement.removed_at.is_(None),
            )
        ).all()

        open_items = [
            KnowledgeItem(
                item_id=req.requirement_id,
                item_type="requirement",
                title=req.title,
                description=req.description or "",
                evidence_count=0,
                last_updated=None,
                contributors=[],
            )
            for req in open_issues
        ]

        # Get lessons learned from reviews and evidence
        lessons = self._extract_lessons_learned(project_id, cutoff_date)

        # Get recommendations from known issues and patterns
        recommendations = self._extract_recommendations(project_id)

        # Get contributor stats
        contributors = self._get_project_contributors(project_id, cutoff_date)

        # Get change statistics
        changes = self._session.scalars(
            select(Commit).where(
                Commit.project_id == project_id,
                Commit.removed_at.is_(None),
                Commit.is_merge.is_(False),
                Commit.authored_at >= cutoff_date,
            )
        ).all()

        total_changes = len(changes)
        total_additions = sum(c.additions for c in changes)
        total_deletions = sum(c.deletions for c in changes)

        # Create report
        report = HandoverReport(
            report_id=f"handover-{project_id}-{datetime.now().strftime('%Y%m%d')}",
            project_id=project_id,
            title=f"Project Handover Report - {project_id}",
            created_at=datetime.now(),
            period_start=cutoff_date,
            period_end=datetime.now(),
            summary=self._generate_summary(completed_items, in_progress_items, open_items),
            completed_items=completed_items,
            in_progress_items=in_progress_items,
            open_issues=open_items,
            lessons_learned=lessons,
            recommendations=recommendations,
            contributors=contributors,
            total_changes=total_changes,
            total_additions=total_additions,
            total_deletions=total_deletions,
        )

        return report

    def generate_area_handover(
        self, project_id: str, file_pattern: str, days_back: int = 90
    ) -> HandoverReport:
        """Generate a handover report for a specific code area."""
        cutoff_date = datetime.now() - timedelta(days=days_back)

        # Get requirements related to this area
        requirements = self._session.scalars(
            select(Requirement).where(
                Requirement.project_id == project_id,
                Requirement.removed_at.is_(None),
            )
        ).all()

        # This is a simplified version - full implementation would match files
        completed_items = []
        in_progress_items = []
        open_items = []

        for req in requirements:
            item = KnowledgeItem(
                item_id=req.requirement_id,
                item_type="requirement",
                title=req.title,
                description=req.description or "",
                evidence_count=self._count_requirement_evidence(project_id, req.requirement_id),
                last_updated=req.changed_on.replace(day=1).replace(month=1) if req.changed_on else None,
                contributors=self._get_requirement_contributors(project_id, req.requirement_id),
            )

            if req.evidence_status == "evidence_complete":
                completed_items.append(item)
            elif req.evidence_status in ["in_progress", "needs_review"]:
                in_progress_items.append(item)
            else:
                open_items.append(item)

        lessons = self._extract_lessons_learned(project_id, cutoff_date)
        recommendations = self._extract_recommendations(project_id)
        contributors = self._get_project_contributors(project_id, cutoff_date)

        return HandoverReport(
            report_id=f"handover-{project_id}-{file_pattern.replace('/', '-')}-{datetime.now().strftime('%Y%m%d')}",
            project_id=project_id,
            title=f"Handover Report - {project_id}/{file_pattern}",
            created_at=datetime.now(),
            period_start=cutoff_date,
            period_end=datetime.now(),
            summary=self._generate_summary(completed_items, in_progress_items, open_items),
            completed_items=completed_items,
            in_progress_items=in_progress_items,
            open_issues=open_items,
            lessons_learned=lessons,
            recommendations=recommendations,
            contributors=contributors,
            total_changes=0,  # Would need file-filtered commits
            total_additions=0,
            total_deletions=0,
        )

    def _count_requirement_evidence(self, project_id: str, requirement_id: str) -> int:
        """Count evidence items for a requirement."""
        return self._session.scalar(
            select(func.count(Relationship.relationship_id)).where(
                Relationship.project_id == project_id,
                Relationship.to_type == "requirement",
                Relationship.to_id == requirement_id,
                Relationship.removed_at.is_(None),
            )
        ) or 0

    def _get_requirement_contributors(
        self, project_id: str, requirement_id: str
    ) -> list[str]:
        """Get developers who worked on a requirement."""
        # Get commits linked to this requirement
        commit_ids = self._session.scalars(
            select(Relationship.from_id).where(
                Relationship.project_id == project_id,
                Relationship.from_type == "commit",
                Relationship.to_type == "requirement",
                Relationship.to_id == requirement_id,
                Relationship.removed_at.is_(None),
            )
        ).all()

        if not commit_ids:
            return []

        authors = self._session.scalars(
            select(Commit.author_name).where(
                Commit.project_id == project_id,
                Commit.commit_id.in_(commit_ids),
            ).distinct()
        ).all()

        return list(authors)

    def _extract_lessons_learned(
        self, project_id: str, since: datetime
    ) -> list[str]:
        """Extract lessons learned from reviews and decisions."""
        lessons = []

        # Get reviews with comments
        reviews = self._session.scalars(
            select(RequirementReview).where(
                RequirementReview.project_id == project_id,
                RequirementReview.reviewed_at >= since,
                RequirementReview.comment.isnot(None),
            )
        ).all()

        for review in reviews[:10]:  # Top 10
            if review.comment and len(review.comment) > 20:
                lessons.append(review.comment)

        return lessons

    def _extract_recommendations(self, project_id: str) -> list[str]:
        """Extract recommendations based on project state."""
        recommendations = []

        # Count unlinked commits
        unlinked = self._session.scalar(
            select(func.count(Commit.commit_id)).where(
                Commit.project_id == project_id,
                Commit.removed_at.is_(None),
                ~Commit.commit_id.in_(
                    select(Relationship.from_id).where(
                        Relationship.project_id == project_id,
                        Relationship.from_type == "commit",
                        Relationship.removed_at.is_(None),
                    )
                ),
            )
        ) or 0

        if unlinked > 0:
            recommendations.append(
                f"Link {unlinked} commits to requirements to improve traceability"
            )

        # Count untested requirements
        untested = self._session.scalar(
            select(func.count(Requirement.requirement_id)).where(
                Requirement.project_id == project_id,
                Requirement.evidence_status == "not_tested",
                Requirement.removed_at.is_(None),
            )
        ) or 0

        if untested > 0:
            recommendations.append(f"Add tests for {untested} untested requirements")

        return recommendations

    def _get_project_contributors(
        self, project_id: str, since: datetime
    ) -> list[tuple[str, int]]:
        """Get top contributors by commit count."""
        commits = self._session.scalars(
            select(Commit).where(
                Commit.project_id == project_id,
                Commit.removed_at.is_(None),
                Commit.authored_at >= since,
            )
        ).all()

        author_counts = {}
        for commit in commits:
            author_counts[commit.author_name] = author_counts.get(commit.author_name, 0) + 1

        # Sort by count descending
        return sorted(author_counts.items(), key=lambda x: x[1], reverse=True)

    def _generate_summary(
        self,
        completed: list[KnowledgeItem],
        in_progress: list[KnowledgeItem],
        open_items: list[KnowledgeItem],
    ) -> str:
        """Generate a summary of project status."""
        total = len(completed) + len(in_progress) + len(open_items)
        if total == 0:
            return "No requirements found in project."

        completion_pct = (len(completed) / total * 100) if total > 0 else 0

        return (
            f"Project has {total} requirements: "
            f"{len(completed)} completed ({completion_pct:.0f}%), "
            f"{len(in_progress)} in progress, "
            f"{len(open_items)} open."
        )
