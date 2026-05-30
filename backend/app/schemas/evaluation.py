from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class EvaluationCase(BaseModel):
    question: str = Field(..., min_length=2)
    expected_source: str
    expected_keywords: list[str] = Field(default_factory=list)
    expected_answer: Optional[str] = None


class EvaluationRunRequest(BaseModel):
    cases: list[EvaluationCase]
    top_k: int = Field(default=5, ge=1, le=12)


class EvaluationResultRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    question: str
    expected_source: str
    expected_answer: Optional[str] = None
    precision: float
    expected_source_found: bool
    citation_accuracy: float
    keyword_coverage: float
    answer_similarity: float
    hallucination_risk: float
    latency_ms: int
    answer: str
    created_at: datetime


class EvaluationRunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    total_cases: int
    avg_precision: float
    avg_keyword_coverage: float
    avg_answer_similarity: float
    avg_hallucination_risk: float
    source_hit_rate: float
    created_at: datetime
    results: list[EvaluationResultRead] = Field(default_factory=list)
