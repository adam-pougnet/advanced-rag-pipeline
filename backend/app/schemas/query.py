from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=2)
    top_k: Optional[int] = Field(default=None, ge=1, le=12)
    include_debug: bool = True


class Citation(BaseModel):
    id: int
    chunk_id: str
    document_id: str
    document_name: str
    page_number: Optional[int] = None
    section_title: Optional[str] = None
    chunk_text: str
    score: float


class RetrievalResult(BaseModel):
    chunk_id: str
    document_id: str
    document_name: str
    page_number: Optional[int] = None
    section_title: Optional[str] = None
    chunk_text: str
    vector_score: float = 0
    keyword_score: float = 0
    final_score: float = 0
    rerank_score: Optional[float] = None


class RetrievalDebug(BaseModel):
    query: str
    rewritten_query: str
    vector_results: list[RetrievalResult]
    bm25_results: list[RetrievalResult]
    merged_results: list[RetrievalResult]
    reranked_results: list[RetrievalResult]
    latency_ms: int


class QueryResponse(BaseModel):
    answer: str
    citations: list[Citation]
    confidence_score: float
    low_confidence: bool
    retrieval_debug: Optional[RetrievalDebug] = None


class QueryHistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    question: str
    answer: str
    latency_ms: int
    confidence_score: float
    citation_count: int
    low_confidence: bool
    created_at: datetime


class HealthResponse(BaseModel):
    status: str
    app: str
    details: dict[str, Any] = Field(default_factory=dict)
