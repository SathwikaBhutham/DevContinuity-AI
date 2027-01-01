"""API endpoints for AI assistant with local LLM."""

from datetime import datetime
from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from app.api.dependencies import AIAssistant
from app.services.ai_assistant import Citation

router = APIRouter(prefix="/api/projects/{project_id}")


class CitationResponse(BaseModel):
    """A source cited in an answer."""

    source_id: str
    source_type: str
    source_title: str | None = None
    relevance_score: float = Field(..., ge=0.0, le=1.0)
    excerpt: str | None = None

    @classmethod
    def from_model(cls, citation: Citation) -> "CitationResponse":
        """Convert service model to API response."""
        return cls(
            source_id=citation.source_id,
            source_type=citation.source_type,
            source_title=citation.source_title,
            relevance_score=citation.relevance_score,
            excerpt=citation.excerpt,
        )


class AskQuestionRequest(BaseModel):
    """A question to ask the AI assistant."""

    question: str = Field(..., min_length=3, max_length=500)


class AskQuestionResponse(BaseModel):
    """An AI-generated answer with citations."""

    question: str
    answer: str
    citations: list[CitationResponse] = Field(default_factory=list)
    model: str
    generated_at: datetime
    retrieval_time_ms: int
    generation_time_ms: int
    search_method: str


@router.post("/ask")
async def ask_question(
    project_id: str,
    request: AskQuestionRequest,
    service: AIAssistant,
) -> AskQuestionResponse:
    """Ask the AI assistant a question about the project."""
    result = service.ask(project_id, request.question)

    return AskQuestionResponse(
        question=result.question,
        answer=result.answer,
        citations=[CitationResponse.from_model(c) for c in result.citations],
        model=result.model,
        generated_at=result.generated_at,
        retrieval_time_ms=result.retrieval_time_ms,
        generation_time_ms=result.generation_time_ms,
        search_method=result.search_method,
    )


@router.get("/ai/health")
async def check_ai_health(
    project_id: str,
    service: AIAssistant,
) -> dict:
    """Check if the AI assistant (Ollama) is healthy and ready."""
    health = service.check_ollama_health()
    return {
        "project_id": project_id,
        "ollama": health,
        "ready": health.get("status") == "healthy" and health.get("has_mistral"),
    }


@router.get("/ai/info")
async def get_ai_info(
    project_id: str,
    service: AIAssistant,
) -> dict:
    """Get information about the AI assistant."""
    health = service.check_ollama_health()

    return {
        "project_id": project_id,
        "model": "Mistral 7B",
        "description": "Local LLM for evidence-backed Q&A",
        "features": [
            "Retrieval-Augmented Generation (RAG)",
            "Evidence-backed answers",
            "Citation tracking",
            "BM25-based retrieval",
        ],
        "ollama_status": health.get("status"),
        "ollama_url": health.get("url"),
        "available_models": health.get("models_available", []),
    }
