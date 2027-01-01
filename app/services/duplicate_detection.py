"""Detect duplicate work using text similarity and semantic matching."""

from collections.abc import Collection
from datetime import datetime
from typing import NamedTuple

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import Requirement, Commit, Decision, Document
from app.services.chunking import TextChunk, TextChunker, ChunkingConfig


class DuplicateMatch(NamedTuple):
    """A potential duplicate work item."""

    query_id: str
    query_type: str
    query_title: str | None
    match_id: str
    match_type: str
    match_title: str | None
    similarity_score: float  # 0.0 to 1.0
    reason: str  # Why they match


class DuplicateGroup(NamedTuple):
    """A group of similar work items."""

    group_id: str
    items: list[tuple[str, str, str | None]]  # (id, type, title)
    average_similarity: float
    created_at: datetime


class DuplicateDetectionService:
    """Find duplicate work across requirements, commits, and decisions."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._chunker = TextChunker(ChunkingConfig())

    def find_duplicates_for_requirement(
        self, project_id: str, requirement_id: str, threshold: float = 0.6
    ) -> list[DuplicateMatch]:
        """Find other requirements that might be duplicates."""
        # Get the requirement
        req = self._session.scalar(
            select(Requirement).where(
                Requirement.project_id == project_id,
                Requirement.requirement_id == requirement_id,
                Requirement.removed_at.is_(None),
            )
        )
        if not req:
            return []

        # Chunk the requirement
        query_chunks = self._chunker.chunk_requirement(
            req.requirement_id, req.title, req.description, req.acceptance_criteria
        )

        # Get all other requirements
        other_reqs = self._session.scalars(
            select(Requirement).where(
                Requirement.project_id == project_id,
                Requirement.removed_at.is_(None),
                Requirement.requirement_id != requirement_id,
            )
        ).all()

        matches = []
        seen = set()

        for other_req in other_reqs:
            # Chunk the other requirement
            other_chunks = self._chunker.chunk_requirement(
                other_req.requirement_id, other_req.title, other_req.description,
                other_req.acceptance_criteria
            )

            # Calculate similarity
            similarity = self._calculate_similarity(query_chunks, other_chunks)

            if similarity >= threshold:
                match_key = (requirement_id, other_req.requirement_id)
                if match_key not in seen:
                    reason = self._explain_similarity(req, other_req, similarity)
                    matches.append(
                        DuplicateMatch(
                            query_id=requirement_id,
                            query_type="requirement",
                            query_title=req.title,
                            match_id=other_req.requirement_id,
                            match_type="requirement",
                            match_title=other_req.title,
                            similarity_score=similarity,
                            reason=reason,
                        )
                    )
                    seen.add(match_key)

        # Sort by similarity
        matches.sort(key=lambda m: m.similarity_score, reverse=True)
        return matches[:20]  # Top 20 matches

    def find_all_duplicates_in_project(
        self, project_id: str, threshold: float = 0.6
    ) -> list[DuplicateMatch]:
        """Find all duplicate requirements in a project."""
        requirements = self._session.scalars(
            select(Requirement).where(
                Requirement.project_id == project_id,
                Requirement.removed_at.is_(None),
            )
        ).all()

        matches = []
        checked = set()

        for i, req1 in enumerate(requirements):
            for req2 in requirements[i + 1 :]:
                pair = (req1.requirement_id, req2.requirement_id)
                if pair in checked:
                    continue
                checked.add(pair)

                chunks1 = self._chunker.chunk_requirement(
                    req1.requirement_id, req1.title, req1.description, req1.acceptance_criteria
                )
                chunks2 = self._chunker.chunk_requirement(
                    req2.requirement_id, req2.title, req2.description, req2.acceptance_criteria
                )

                similarity = self._calculate_similarity(chunks1, chunks2)

                if similarity >= threshold:
                    reason = self._explain_similarity(req1, req2, similarity)
                    matches.append(
                        DuplicateMatch(
                            query_id=req1.requirement_id,
                            query_type="requirement",
                            query_title=req1.title,
                            match_id=req2.requirement_id,
                            match_type="requirement",
                            match_title=req2.title,
                            similarity_score=similarity,
                            reason=reason,
                        )
                    )

        matches.sort(key=lambda m: m.similarity_score, reverse=True)
        return matches

    def _calculate_similarity(
        self, chunks1: list[TextChunk], chunks2: list[TextChunk]
    ) -> float:
        """Calculate similarity between two sets of chunks (BM25-like)."""
        if not chunks1 or not chunks2:
            return 0.0

        # Extract keywords from chunks
        text1 = " ".join(c.text for c in chunks1).lower()
        text2 = " ".join(c.text for c in chunks2).lower()

        # Simple keyword overlap with TF-IDF-like scoring
        words1 = set(self._tokenize(text1))
        words2 = set(self._tokenize(text2))

        if not words1 or not words2:
            return 0.0

        intersection = words1 & words2
        union = words1 | words2

        # Jaccard similarity
        jaccard = len(intersection) / len(union) if union else 0.0

        # Boost score if titles/first chunks are similar
        if chunks1 and chunks2:
            first_sim = self._text_similarity(chunks1[0].text, chunks2[0].text)
            # Weight: 30% title similarity, 70% full text
            score = (0.3 * first_sim) + (0.7 * jaccard)
        else:
            score = jaccard

        return min(score, 1.0)

    def _tokenize(self, text: str) -> list[str]:
        """Extract meaningful tokens from text."""
        import re

        # Remove common stop words
        stop_words = {
            "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
            "is", "are", "was", "were", "be", "been", "being", "have", "has",
            "had", "do", "does", "did", "will", "would", "could", "should",
            "may", "might", "must", "can", "that", "this", "it", "with", "by",
            "from", "as", "of", "if", "about", "which", "who", "when", "where",
            "what", "why", "how", "all", "each", "every", "both", "few", "some",
            "any", "many", "more", "most", "other", "such", "no", "not", "only",
            "same", "so", "than", "too", "very", "just", "up", "down", "out",
        }

        # Tokenize
        tokens = re.findall(r'\b\w+\b', text.lower())

        # Filter: remove stop words and single characters
        return [t for t in tokens if t not in stop_words and len(t) > 2]

    def _text_similarity(self, text1: str, text2: str) -> float:
        """Calculate similarity between two text strings."""
        words1 = set(self._tokenize(text1))
        words2 = set(self._tokenize(text2))

        if not words1 or not words2:
            return 0.0

        intersection = words1 & words2
        union = words1 | words2

        return len(intersection) / len(union) if union else 0.0

    def _explain_similarity(
        self, req1: Requirement, req2: Requirement, score: float
    ) -> str:
        """Generate a human-readable explanation of why items are similar."""
        if score >= 0.8:
            return "Very similar titles and descriptions"
        elif score >= 0.7:
            return "Significant overlap in content"
        elif score >= 0.6:
            return "Similar keywords and topics"
        else:
            return "Possible duplicate"

    def group_duplicates(
        self, matches: list[DuplicateMatch]
    ) -> list[DuplicateGroup]:
        """Group duplicate matches into related sets."""
        # Build a graph of related items
        groups = {}
        group_counter = 0

        for match in matches:
            # Find if query or match already in a group
            query_group = None
            match_group = None

            for gid, group in groups.items():
                item_ids = {item[0] for item in group}
                if match.query_id in item_ids:
                    query_group = gid
                if match.match_id in item_ids:
                    match_group = gid

            if query_group is None and match_group is None:
                # Create new group
                gid = f"group-{group_counter}"
                group_counter += 1
                groups[gid] = [
                    (match.query_id, match.query_type, match.query_title),
                    (match.match_id, match.match_type, match.match_title),
                ]
            elif query_group == match_group:
                # Already in same group
                pass
            elif query_group is not None and match_group is None:
                # Add match to query's group
                item_ids = {item[0] for item in groups[query_group]}
                if match.match_id not in item_ids:
                    groups[query_group].append(
                        (match.match_id, match.match_type, match.match_title)
                    )
            elif match_group is not None and query_group is None:
                # Add query to match's group
                item_ids = {item[0] for item in groups[match_group]}
                if match.query_id not in item_ids:
                    groups[match_group].insert(
                        0, (match.query_id, match.query_type, match.query_title)
                    )

        # Convert to DuplicateGroup objects
        result = []
        for gid, items in groups.items():
            # Calculate average similarity for items in this group
            avg_sim = 0.6  # Placeholder
            result.append(
                DuplicateGroup(
                    group_id=gid,
                    items=items,
                    average_similarity=avg_sim,
                    created_at=datetime.now(),
                )
            )

        return result
