"""Suggest links for requirements without documented evidence."""

from typing import NamedTuple

from sqlalchemy import and_, select, text
from sqlalchemy.orm import Session

from app.database.models import (
    Commit,
    Relationship,
    Requirement,
    Task,
)


class SuggestedLink(NamedTuple):
    """A proposed relationship between two items."""

    from_type: str
    from_id: str
    relationship_type: str
    to_type: str
    to_id: str
    to_title: str
    reason: str
    confidence: float  # 0 to 1


class SuggestionsService:
    """Find likely links for requirements that lack documented evidence."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def suggest_for_requirement(
        self, project_id: str, requirement_id: str
    ) -> list[SuggestedLink]:
        """Find unlinked commits and tasks that likely implement this requirement."""
        requirement = self._session.get(Requirement, (project_id, requirement_id))
        if not requirement:
            return []

        # Only suggest for requirements without documented links
        has_documented = self._session.scalar(
            select(Relationship).where(
                Relationship.project_id == project_id,
                Relationship.from_type == "requirement",
                Relationship.from_id == requirement_id,
                Relationship.origin == "documented",
                Relationship.removed_at.is_(None),
            )
        )
        if has_documented:
            return []

        suggestions: list[SuggestedLink] = []

        # Suggest commits that mention the requirement ID
        suggestions.extend(
            self._suggest_commits_by_id(project_id, requirement_id, requirement.title)
        )

        # Suggest tasks that mention the requirement ID
        suggestions.extend(self._suggest_tasks_by_id(project_id, requirement_id))

        # Sort by confidence descending, dedup
        seen: set[tuple[str, str, str, str, str]] = set()
        unique_suggestions = []
        for s in sorted(suggestions, key=lambda x: x.confidence, reverse=True):
            key = (s.from_type, s.from_id, s.relationship_type, s.to_type, s.to_id)
            if key not in seen:
                seen.add(key)
                unique_suggestions.append(s)

        return unique_suggestions

    def _suggest_commits_by_id(
        self, project_id: str, requirement_id: str, requirement_title: str
    ) -> list[SuggestedLink]:
        """Find commits that mention the requirement ID."""
        suggestions = []
        commits = self._session.scalars(
            select(Commit).where(
                Commit.project_id == project_id,
                Commit.removed_at.is_(None),
            )
        )

        for commit in commits:
            # Check if requirement ID is mentioned in commit message
            req_id_lower = requirement_id.lower()
            commit_text = (
                f"{commit.title} {commit.description or ''}".lower()
            )

            if req_id_lower in commit_text:
                # Check if this link already exists (as rejected or unverified)
                existing = self._session.scalar(
                    select(Relationship).where(
                        Relationship.project_id == project_id,
                        Relationship.from_type == "requirement",
                        Relationship.from_id == requirement_id,
                        Relationship.to_type == "commit",
                        Relationship.to_id == commit.commit_id,
                    )
                )
                if existing:
                    continue

                suggestions.append(
                    SuggestedLink(
                        from_type="requirement",
                        from_id=requirement_id,
                        relationship_type="implemented_by",
                        to_type="commit",
                        to_id=commit.commit_id,
                        to_title=commit.title[:50],
                        reason=f"Commit message contains '{requirement_id}'",
                        confidence=0.95,
                    )
                )

        return suggestions

    def _suggest_tasks_by_id(
        self, project_id: str, requirement_id: str
    ) -> list[SuggestedLink]:
        """Find tasks that mention the requirement ID."""
        suggestions = []
        tasks = self._session.scalars(
            select(Task).where(
                Task.project_id == project_id,
                Task.removed_at.is_(None),
            )
        )

        for task in tasks:
            # Check if requirement ID is mentioned in task description
            req_id_lower = requirement_id.lower()
            task_text = (task.description or "").lower()

            if req_id_lower in task_text:
                # Check if this link already exists
                existing = self._session.scalar(
                    select(Relationship).where(
                        Relationship.project_id == project_id,
                        Relationship.from_type == "requirement",
                        Relationship.from_id == requirement_id,
                        Relationship.to_type == "task",
                        Relationship.to_id == task.task_id,
                    )
                )
                if existing:
                    continue

                suggestions.append(
                    SuggestedLink(
                        from_type="requirement",
                        from_id=requirement_id,
                        relationship_type="tracked_by",
                        to_type="task",
                        to_id=task.task_id,
                        to_title=task.task_id,
                        reason=f"Task description contains '{requirement_id}'",
                        confidence=0.85,
                    )
                )

        return suggestions

    def auto_accept_high_confidence(
        self, project_id: str, confidence_threshold: float = 0.90
    ) -> int:
        """Create suggested links for high-confidence matches. Return count."""
        count = 0
        requirements = self._session.scalars(
            select(Requirement).where(
                Requirement.project_id == project_id,
                Requirement.removed_at.is_(None),
            )
        )

        for requirement in requirements:
            suggestions = self.suggest_for_requirement(
                project_id, requirement.requirement_id
            )
            for suggestion in suggestions:
                if suggestion.confidence >= confidence_threshold:
                    existing = self._session.scalar(
                        select(Relationship).where(
                            Relationship.project_id == project_id,
                            Relationship.from_type == suggestion.from_type,
                            Relationship.from_id == suggestion.from_id,
                            Relationship.relationship_type == suggestion.relationship_type,
                            Relationship.to_type == suggestion.to_type,
                            Relationship.to_id == suggestion.to_id,
                        )
                    )
                    if not existing:
                        self._create_suggested_link(suggestion, project_id)
                        count += 1

        return count

    def _create_suggested_link(
        self, suggestion: SuggestedLink, project_id: str
    ) -> Relationship:
        """Create a suggested relationship."""
        link = Relationship(
            project_id=project_id,
            from_type=suggestion.from_type,
            from_id=suggestion.from_id,
            relationship_type=suggestion.relationship_type,
            to_type=suggestion.to_type,
            to_id=suggestion.to_id,
            origin="suggested",
            confidence=suggestion.confidence,
            verification_status="unverified",
        )
        self._session.add(link)
        return link
