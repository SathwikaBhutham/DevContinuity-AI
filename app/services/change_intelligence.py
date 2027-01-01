"""Analyze code changes and their documented reasons."""

from collections.abc import Collection
from datetime import datetime
from typing import NamedTuple

from sqlalchemy import and_, select, desc, func
from sqlalchemy.orm import Session

from app.database.models import (
    Commit,
    CommitFile,
    Relationship,
    RelationshipEvidence,
    Requirement,
)


class CommitChange(NamedTuple):
    """A code change with its context."""

    commit_id: str
    title: str
    description: str | None
    author_name: str
    authored_at: datetime
    additions: int
    deletions: int
    is_merge: bool
    files_changed: int
    linked_requirement_ids: list[str]
    linked_decision_ids: list[str]
    reason_evidence: str | None


class ChangeHistory(NamedTuple):
    """Changes for a requirement or time period."""

    item_id: str
    item_type: str
    total_changes: int
    first_change_at: datetime | None
    last_change_at: datetime | None
    total_additions: int
    total_deletions: int
    changes: list[CommitChange]


class CommitStats(NamedTuple):
    """Statistics about commits in a project."""

    total_commits: int
    total_unlinked: int
    total_additions: int
    total_deletions: int
    average_change_size: float
    most_active_files: list[tuple[str, int]]
    top_authors: list[tuple[str, int]]


class ChangeIntelligenceService:
    """Analyze what changed, when, and why."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def changes_for_requirement(
        self, project_id: str, requirement_id: str
    ) -> ChangeHistory:
        """Get all commits linked to a requirement."""
        # Find all commits linked to this requirement
        linked_commits = self._session.scalars(
            select(Relationship.from_id)
            .where(
                Relationship.project_id == project_id,
                Relationship.from_type == "commit",
                Relationship.to_type == "requirement",
                Relationship.to_id == requirement_id,
                Relationship.removed_at.is_(None),
            )
            .distinct()
        ).all()

        commits = []
        total_additions = 0
        total_deletions = 0
        first_change = None
        last_change = None

        for commit_id in linked_commits:
            commit = self._session.scalar(
                select(Commit).where(
                    Commit.project_id == project_id, Commit.commit_id == commit_id
                )
            )
            if not commit:
                continue

            # Count files changed
            files_changed = self._session.scalar(
                select(func.count(CommitFile.file_path)).where(
                    CommitFile.project_id == project_id,
                    CommitFile.commit_id == commit_id,
                )
            )

            # Get linked decisions and evidence
            linked_decisions = self._session.scalars(
                select(Relationship.to_id).where(
                    Relationship.project_id == project_id,
                    Relationship.from_type == "commit",
                    Relationship.from_id == commit_id,
                    Relationship.to_type == "decision",
                    Relationship.removed_at.is_(None),
                )
            ).all()

            reason_evidence = self._get_relationship_evidence(
                project_id, "commit", commit_id, "requirement", requirement_id
            )

            change = CommitChange(
                commit_id=commit_id,
                title=commit.title,
                description=commit.description,
                author_name=commit.author_name,
                authored_at=commit.authored_at,
                additions=commit.additions,
                deletions=commit.deletions,
                is_merge=commit.is_merge,
                files_changed=files_changed or 0,
                linked_requirement_ids=[requirement_id],
                linked_decision_ids=list(linked_decisions),
                reason_evidence=reason_evidence,
            )
            commits.append(change)

            total_additions += commit.additions
            total_deletions += commit.deletions

            if first_change is None or commit.authored_at < first_change:
                first_change = commit.authored_at
            if last_change is None or commit.authored_at > last_change:
                last_change = commit.authored_at

        # Sort by date descending
        commits.sort(key=lambda c: c.authored_at, reverse=True)

        return ChangeHistory(
            item_id=requirement_id,
            item_type="requirement",
            total_changes=len(commits),
            first_change_at=first_change,
            last_change_at=last_change,
            total_additions=total_additions,
            total_deletions=total_deletions,
            changes=commits,
        )

    def unlinked_changes(self, project_id: str, limit: int = 50) -> list[CommitChange]:
        """Find commits without documented reasons (no linked requirements or decisions)."""
        # Get all commits for the project
        all_commits = self._session.scalars(
            select(Commit)
            .where(
                Commit.project_id == project_id,
                Commit.removed_at.is_(None),
                Commit.is_merge.is_(False),  # Exclude merge commits
            )
            .order_by(desc(Commit.authored_at))
            .limit(limit * 3)  # Get more to filter
        ).all()

        unlinked = []
        for commit in all_commits:
            # Check if this commit has any links to requirements or decisions
            has_links = self._session.scalar(
                select(Relationship).where(
                    Relationship.project_id == project_id,
                    Relationship.from_type == "commit",
                    Relationship.from_id == commit.commit_id,
                    Relationship.removed_at.is_(None),
                )
            )

            if not has_links:
                files_changed = self._session.scalar(
                    select(func.count(CommitFile.file_path)).where(
                        CommitFile.project_id == project_id,
                        CommitFile.commit_id == commit.commit_id,
                    )
                )

                change = CommitChange(
                    commit_id=commit.commit_id,
                    title=commit.title,
                    description=commit.description,
                    author_name=commit.author_name,
                    authored_at=commit.authored_at,
                    additions=commit.additions,
                    deletions=commit.deletions,
                    is_merge=commit.is_merge,
                    files_changed=files_changed or 0,
                    linked_requirement_ids=[],
                    linked_decision_ids=[],
                    reason_evidence=None,
                )
                unlinked.append(change)

                if len(unlinked) >= limit:
                    break

        return unlinked

    def changes_by_file(
        self, project_id: str, file_path: str
    ) -> list[CommitChange]:
        """Get all commits that modified a specific file."""
        # Find commits that touched this file
        commit_ids = self._session.scalars(
            select(CommitFile.commit_id)
            .where(
                CommitFile.project_id == project_id,
                CommitFile.file_path == file_path,
            )
            .distinct()
        ).all()

        commits = []
        for commit_id in commit_ids:
            commit = self._session.scalar(
                select(Commit).where(
                    Commit.project_id == project_id, Commit.commit_id == commit_id
                )
            )
            if not commit:
                continue

            files_changed = self._session.scalar(
                select(func.count(CommitFile.file_path)).where(
                    CommitFile.project_id == project_id,
                    CommitFile.commit_id == commit_id,
                )
            )

            # Get linked requirements and decisions
            linked_requirements = self._session.scalars(
                select(Relationship.to_id).where(
                    Relationship.project_id == project_id,
                    Relationship.from_type == "commit",
                    Relationship.from_id == commit_id,
                    Relationship.to_type == "requirement",
                    Relationship.removed_at.is_(None),
                )
            ).all()

            linked_decisions = self._session.scalars(
                select(Relationship.to_id).where(
                    Relationship.project_id == project_id,
                    Relationship.from_type == "commit",
                    Relationship.from_id == commit_id,
                    Relationship.to_type == "decision",
                    Relationship.removed_at.is_(None),
                )
            ).all()

            change = CommitChange(
                commit_id=commit_id,
                title=commit.title,
                description=commit.description,
                author_name=commit.author_name,
                authored_at=commit.authored_at,
                additions=commit.additions,
                deletions=commit.deletions,
                is_merge=commit.is_merge,
                files_changed=files_changed or 0,
                linked_requirement_ids=list(linked_requirements),
                linked_decision_ids=list(linked_decisions),
                reason_evidence=None,
            )
            commits.append(change)

        commits.sort(key=lambda c: c.authored_at, reverse=True)
        return commits

    def _count_linked_changes(
        self, project_id: str, requirement_id: str
    ) -> int:
        """Count commits linked to a requirement."""
        return self._session.scalar(
            select(func.count(Relationship.relationship_id).distinct()).where(
                Relationship.project_id == project_id,
                Relationship.from_type == "commit",
                Relationship.to_type == "requirement",
                Relationship.to_id == requirement_id,
                Relationship.removed_at.is_(None),
            )
        ) or 0

    def project_stats(self, project_id: str) -> CommitStats:
        """Get overall statistics about commits in a project."""
        all_commits = self._session.scalars(
            select(Commit).where(
                Commit.project_id == project_id,
                Commit.removed_at.is_(None),
                Commit.is_merge.is_(False),
            )
        ).all()

        total_commits = len(all_commits)
        total_additions = sum(c.additions for c in all_commits)
        total_deletions = sum(c.deletions for c in all_commits)
        average_change = (total_additions + total_deletions) / total_commits if total_commits > 0 else 0

        # Get most active files
        file_changes = {}
        for commit in all_commits:
            files = self._session.scalars(
                select(CommitFile.file_path).where(
                    CommitFile.project_id == project_id,
                    CommitFile.commit_id == commit.commit_id,
                )
            ).all()
            for f in files:
                file_changes[f] = file_changes.get(f, 0) + 1

        most_active = sorted(file_changes.items(), key=lambda x: x[1], reverse=True)[:10]

        # Get top authors
        author_commits = {}
        for commit in all_commits:
            author_commits[commit.author_name] = author_commits.get(commit.author_name, 0) + 1

        top_authors = sorted(author_commits.items(), key=lambda x: x[1], reverse=True)[:10]

        # Count unlinked
        unlinked_count = len(self.unlinked_changes(project_id, limit=total_commits))

        return CommitStats(
            total_commits=total_commits,
            total_unlinked=unlinked_count,
            total_additions=total_additions,
            total_deletions=total_deletions,
            average_change_size=average_change,
            most_active_files=most_active,
            top_authors=top_authors,
        )

    def significant_changes(
        self, project_id: str, min_additions: int = 100
    ) -> list[CommitChange]:
        """Find commits with significant changes (large additions)."""
        commits = self._session.scalars(
            select(Commit)
            .where(
                Commit.project_id == project_id,
                Commit.removed_at.is_(None),
                Commit.is_merge.is_(False),
                Commit.additions >= min_additions,
            )
            .order_by(desc(Commit.additions))
        ).all()

        changes = []
        for commit in commits[:50]:  # Limit to top 50
            files_changed = self._session.scalar(
                select(func.count(CommitFile.file_path)).where(
                    CommitFile.project_id == project_id,
                    CommitFile.commit_id == commit.commit_id,
                )
            )

            linked_requirements = self._session.scalars(
                select(Relationship.to_id).where(
                    Relationship.project_id == project_id,
                    Relationship.from_type == "commit",
                    Relationship.from_id == commit.commit_id,
                    Relationship.to_type == "requirement",
                    Relationship.removed_at.is_(None),
                )
            ).all()

            linked_decisions = self._session.scalars(
                select(Relationship.to_id).where(
                    Relationship.project_id == project_id,
                    Relationship.from_type == "commit",
                    Relationship.from_id == commit.commit_id,
                    Relationship.to_type == "decision",
                    Relationship.removed_at.is_(None),
                )
            ).all()

            change = CommitChange(
                commit_id=commit.commit_id,
                title=commit.title,
                description=commit.description,
                author_name=commit.author_name,
                authored_at=commit.authored_at,
                additions=commit.additions,
                deletions=commit.deletions,
                is_merge=commit.is_merge,
                files_changed=files_changed or 0,
                linked_requirement_ids=list(linked_requirements),
                linked_decision_ids=list(linked_decisions),
                reason_evidence=None,
            )
            changes.append(change)

        return changes

    def _get_relationship_evidence(
        self, project_id: str, from_type: str, from_id: str,
        to_type: str, to_id: str
    ) -> str | None:
        """Get the evidence text for a relationship."""
        evidence = self._session.scalar(
            select(RelationshipEvidence.excerpt).where(
                RelationshipEvidence.relationship_id.in_(
                    select(Relationship.relationship_id).where(
                        Relationship.project_id == project_id,
                        Relationship.from_type == from_type,
                        Relationship.from_id == from_id,
                        Relationship.to_type == to_type,
                        Relationship.to_id == to_id,
                        Relationship.removed_at.is_(None),
                    )
                )
            )
            .order_by(desc(RelationshipEvidence.evidence_id))
            .limit(1)
        )
        return evidence
