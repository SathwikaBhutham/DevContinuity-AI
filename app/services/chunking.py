"""Split text into manageable chunks for search and analysis."""

from dataclasses import dataclass
from typing import NamedTuple


class TextChunk(NamedTuple):
    """A piece of text with its source context."""

    chunk_id: str
    text: str
    source_type: str  # "requirement", "commit", "document", "decision", "task"
    source_id: str  # requirement_id, commit_id, file_path, decision_id, task_id
    source_title: str | None
    chunk_index: int
    total_chunks: int
    metadata: dict[str, str | None]


@dataclass
class ChunkingConfig:
    """Configuration for text chunking."""

    target_chunk_size: int = 300  # Approximate words per chunk
    overlap_words: int = 50  # Overlap between chunks for context
    min_chunk_size: int = 50  # Minimum words to create a chunk


class TextChunker:
    """Split text into chunks for indexing."""

    def __init__(self, config: ChunkingConfig | None = None) -> None:
        self.config = config or ChunkingConfig()

    def chunk_requirement(
        self, requirement_id: str, title: str, description: str | None,
        acceptance_criteria: list[str] | None = None
    ) -> list[TextChunk]:
        """Chunk a requirement into searchable pieces."""
        chunks = []
        all_text = f"{title}\n\n"

        if description:
            all_text += description + "\n\n"

        if acceptance_criteria:
            all_text += "Acceptance Criteria:\n"
            all_text += "\n".join(f"- {c}" for c in acceptance_criteria)

        text_chunks = self._split_text(all_text)

        for i, chunk_text in enumerate(text_chunks):
            chunk = TextChunk(
                chunk_id=f"req-{requirement_id}-{i}",
                text=chunk_text,
                source_type="requirement",
                source_id=requirement_id,
                source_title=title,
                chunk_index=i,
                total_chunks=len(text_chunks),
                metadata={
                    "requirement_id": requirement_id,
                    "title": title,
                },
            )
            chunks.append(chunk)

        return chunks

    def chunk_commit(
        self, commit_id: str, title: str, description: str | None,
        author_name: str
    ) -> list[TextChunk]:
        """Chunk a commit into searchable pieces."""
        chunks = []
        all_text = f"{title}\n\n"

        if description:
            all_text += description

        text_chunks = self._split_text(all_text)

        for i, chunk_text in enumerate(text_chunks):
            chunk = TextChunk(
                chunk_id=f"commit-{commit_id}-{i}",
                text=chunk_text,
                source_type="commit",
                source_id=commit_id,
                source_title=title,
                chunk_index=i,
                total_chunks=len(text_chunks),
                metadata={
                    "commit_id": commit_id,
                    "title": title,
                    "author": author_name,
                },
            )
            chunks.append(chunk)

        return chunks

    def chunk_document(
        self, file_path: str, content: str
    ) -> list[TextChunk]:
        """Chunk a document into searchable pieces."""
        chunks = []
        text_chunks = self._split_text(content)

        for i, chunk_text in enumerate(text_chunks):
            chunk = TextChunk(
                chunk_id=f"doc-{file_path.replace('/', '-')}-{i}",
                text=chunk_text,
                source_type="document",
                source_id=file_path,
                source_title=file_path.split('/')[-1],
                chunk_index=i,
                total_chunks=len(text_chunks),
                metadata={
                    "file_path": file_path,
                },
            )
            chunks.append(chunk)

        return chunks

    def chunk_decision(
        self, decision_id: str, title: str, problem: str | None,
        decision: str | None, reason: str | None
    ) -> list[TextChunk]:
        """Chunk a decision record into searchable pieces."""
        chunks = []
        all_text = f"{title}\n\n"

        if problem:
            all_text += f"Problem: {problem}\n\n"
        if decision:
            all_text += f"Decision: {decision}\n\n"
        if reason:
            all_text += f"Reason: {reason}"

        text_chunks = self._split_text(all_text)

        for i, chunk_text in enumerate(text_chunks):
            chunk = TextChunk(
                chunk_id=f"decision-{decision_id}-{i}",
                text=chunk_text,
                source_type="decision",
                source_id=decision_id,
                source_title=title,
                chunk_index=i,
                total_chunks=len(text_chunks),
                metadata={
                    "decision_id": decision_id,
                    "title": title,
                },
            )
            chunks.append(chunk)

        return chunks

    def _split_text(self, text: str) -> list[str]:
        """Split text by sentences and word count."""
        if not text.strip():
            return []

        # Split by newlines first to preserve structure
        paragraphs = text.split('\n\n')
        chunks = []
        current_chunk = []
        current_words = 0

        for paragraph in paragraphs:
            if not paragraph.strip():
                continue

            para_words = len(paragraph.split())

            # If paragraph itself is larger than target, split it
            if para_words > self.config.target_chunk_size * 1.5:
                if current_chunk:
                    chunks.append('\n\n'.join(current_chunk))
                    current_chunk = []
                    current_words = 0

                # Split large paragraph by sentences
                sentences = self._split_sentences(paragraph)
                for sentence in sentences:
                    sent_words = len(sentence.split())

                    if current_words + sent_words > self.config.target_chunk_size and current_chunk:
                        chunks.append('\n'.join(current_chunk))
                        current_chunk = [sentence]
                        current_words = sent_words
                    else:
                        current_chunk.append(sentence)
                        current_words += sent_words
            else:
                # Add paragraph to current chunk
                if current_words + para_words > self.config.target_chunk_size and current_chunk:
                    chunks.append('\n\n'.join(current_chunk))
                    current_chunk = [paragraph]
                    current_words = para_words
                else:
                    current_chunk.append(paragraph)
                    current_words += para_words

        if current_chunk and current_words >= self.config.min_chunk_size:
            chunks.append('\n\n'.join(current_chunk))

        return chunks if chunks else [text[:200]]  # Return at least something

    def _split_sentences(self, text: str) -> list[str]:
        """Split text by sentence boundaries."""
        import re
        sentences = re.split(r'(?<=[.!?])\s+', text)
        return [s.strip() for s in sentences if s.strip()]
