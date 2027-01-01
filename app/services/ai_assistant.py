"""AI assistant with retrieval-augmented generation (RAG) using local Ollama."""

from collections.abc import Collection
from datetime import datetime
from typing import NamedTuple
import re

from sqlalchemy import select, desc
from sqlalchemy.orm import Session

from app.database.models import (
    Requirement,
    Commit,
    Decision,
    Document,
    Relationship,
)
from app.services.chunking import TextChunk, TextChunker, ChunkingConfig
from app.services.duplicate_detection import DuplicateDetectionService


class Citation(NamedTuple):
    """A source cited in an answer."""

    source_id: str
    source_type: str  # "requirement", "commit", "decision", "document"
    source_title: str | None
    relevance_score: float  # 0.0 to 1.0
    excerpt: str | None


class AIAnswer(NamedTuple):
    """An AI-generated answer with citations."""

    question: str
    answer: str
    citations: list[Citation]
    model: str
    generated_at: datetime
    retrieval_time_ms: int
    generation_time_ms: int
    search_method: str  # "bm25", "semantic", "hybrid"


class AIAssistantService:
    """Answer questions about a project using local LLM with citations."""

    def __init__(self, session: Session, ollama_base_url: str = "http://localhost:11434") -> None:
        self._session = session
        self._ollama_url = ollama_base_url
        self._chunker = TextChunker(ChunkingConfig())
        self._duplicate_service = DuplicateDetectionService(session)
        self._model = "mistral"  # Default model

    def ask(self, project_id: str, question: str) -> AIAnswer:
        """Answer a question about the project with citations."""
        import time
        from app.services.duplicate_detection import DuplicateDetectionService

        start_time = time.time()

        # 1. Retrieve relevant context
        relevant_chunks = self._retrieve_context(project_id, question)
        retrieval_time = (time.time() - start_time) * 1000

        # 2. Build context for the LLM
        context = self._build_context(relevant_chunks)

        # 3. Generate answer using Ollama
        gen_start = time.time()
        answer = self._generate_with_ollama(question, context)
        generation_time = (time.time() - gen_start) * 1000

        # 4. Extract citations from context
        citations = self._extract_citations(relevant_chunks, answer)

        return AIAnswer(
            question=question,
            answer=answer,
            citations=citations,
            model=self._model,
            generated_at=datetime.now(),
            retrieval_time_ms=int(retrieval_time),
            generation_time_ms=int(generation_time),
            search_method="bm25",
        )

    def _retrieve_context(self, project_id: str, question: str) -> list[tuple[TextChunk, float]]:
        """Retrieve relevant chunks from the knowledge base."""
        # Get all requirements, commits, decisions
        requirements = self._session.scalars(
            select(Requirement).where(
                Requirement.project_id == project_id,
                Requirement.removed_at.is_(None),
            )
        ).all()

        commits = self._session.scalars(
            select(Commit).where(
                Commit.project_id == project_id,
                Commit.removed_at.is_(None),
            )
        ).all()

        decisions = self._session.scalars(
            select(Decision).where(
                Decision.project_id == project_id,
                Decision.removed_at.is_(None),
            )
        ).all()

        # Chunk all content
        all_chunks = []

        for req in requirements:
            chunks = self._chunker.chunk_requirement(
                req.requirement_id, req.title, req.description, req.acceptance_criteria
            )
            all_chunks.extend(chunks)

        for commit in commits:
            chunks = self._chunker.chunk_commit(
                commit.commit_id, commit.title, commit.description, commit.author_name
            )
            all_chunks.extend(chunks)

        for decision in decisions:
            chunks = self._chunker.chunk_decision(
                decision.decision_id, decision.title, decision.problem,
                decision.decision, decision.reason
            )
            all_chunks.extend(chunks)

        # Score and rank chunks using BM25-like similarity
        ranked = []
        question_words = set(self._tokenize(question))

        for chunk in all_chunks:
            chunk_words = set(self._tokenize(chunk.text))

            if not question_words or not chunk_words:
                continue

            # BM25-like scoring
            intersection = question_words & chunk_words
            union = question_words | chunk_words
            jaccard = len(intersection) / len(union) if union else 0.0

            if jaccard > 0.1:  # Minimum threshold
                ranked.append((chunk, jaccard))

        # Sort by score descending
        ranked.sort(key=lambda x: x[1], reverse=True)

        # Return top 5 chunks
        return ranked[:5]

    def _build_context(self, chunks: list[tuple[TextChunk, float]]) -> str:
        """Build context string from retrieved chunks."""
        if not chunks:
            return "No relevant information found in the knowledge base."

        context_lines = ["## Relevant Information:\n"]

        for i, (chunk, score) in enumerate(chunks, 1):
            context_lines.append(f"### Source {i} ({chunk.source_type}: {chunk.source_id})")
            context_lines.append(f"Relevance: {score:.1%}\n")
            context_lines.append(chunk.text[:500])  # First 500 chars
            context_lines.append("\n")

        return "\n".join(context_lines)

    def _generate_with_ollama(self, question: str, context: str) -> str:
        """Generate an answer using Ollama."""
        import json
        import urllib.request
        import urllib.error

        # Build the prompt
        system_prompt = (
            "You are a helpful AI assistant that answers questions about software projects. "
            "Answer based on the provided context. Be concise and factual. "
            "If the context doesn't contain relevant information, say so."
        )

        user_prompt = f"Context:\n{context}\n\nQuestion: {question}"

        payload = {
            "model": self._model,
            "prompt": f"{system_prompt}\n\n{user_prompt}",
            "stream": False,
        }

        try:
            req = urllib.request.Request(
                f"{self._ollama_url}/api/generate",
                data=json.dumps(payload).encode(),
                headers={"Content-Type": "application/json"},
            )

            with urllib.request.urlopen(req, timeout=30) as response:
                result = json.loads(response.read())
                return result.get("response", "Unable to generate answer").strip()

        except urllib.error.URLError as e:
            return f"Error connecting to Ollama: {str(e)}. Is Ollama running on {self._ollama_url}?"
        except Exception as e:
            return f"Error generating answer: {str(e)}"

    def _extract_citations(
        self, chunks: list[tuple[TextChunk, float]], answer: str
    ) -> list[Citation]:
        """Extract citations from retrieved chunks."""
        citations = []

        for chunk, score in chunks:
            # Check if chunk content appears in answer (simple heuristic)
            chunk_words = set(self._tokenize(chunk.text))
            answer_words = set(self._tokenize(answer))

            overlap = len(chunk_words & answer_words)
            if overlap > 3:  # Minimum overlap threshold
                citation = Citation(
                    source_id=chunk.source_id,
                    source_type=chunk.source_type,
                    source_title=chunk.source_title,
                    relevance_score=score,
                    excerpt=chunk.text[:200],  # First 200 chars as excerpt
                )
                citations.append(citation)

        # Sort by relevance
        citations.sort(key=lambda c: c.relevance_score, reverse=True)
        return citations[:3]  # Top 3 citations

    def _tokenize(self, text: str) -> list[str]:
        """Extract meaningful tokens from text."""
        stop_words = {
            "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
            "is", "are", "was", "were", "be", "been", "being", "have", "has",
            "had", "do", "does", "did", "will", "would", "could", "should",
            "may", "might", "must", "can", "that", "this", "it", "with", "by",
            "from", "as", "of", "if", "about", "which", "who", "when", "where",
        }

        tokens = re.findall(r"\b\w+\b", text.lower())
        return [t for t in tokens if t not in stop_words and len(t) > 2]

    def check_ollama_health(self) -> dict:
        """Check if Ollama is running and accessible."""
        import json
        import urllib.request
        import urllib.error

        try:
            req = urllib.request.Request(
                f"{self._ollama_url}/api/tags",
                headers={"Content-Type": "application/json"},
            )

            with urllib.request.urlopen(req, timeout=5) as response:
                result = json.loads(response.read())
                models = result.get("models", [])

                return {
                    "status": "healthy",
                    "url": self._ollama_url,
                    "models_available": [m.get("name") for m in models],
                    "has_mistral": any("mistral" in m.get("name", "") for m in models),
                }

        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e),
                "url": self._ollama_url,
            }
