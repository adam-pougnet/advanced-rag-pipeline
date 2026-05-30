from __future__ import annotations

from pydantic import BaseModel


class MetricPoint(BaseModel):
    label: str
    value: float


class DashboardMetrics(BaseModel):
    uploaded_documents: int
    processing_documents: int
    failed_documents: int
    chunks_created: int
    average_chunk_length: float
    average_retrieval_latency_ms: float
    average_generation_latency_ms: float
    total_query_count: int
    retrieval_confidence_score: float
    citation_coverage_percentage: float
    low_confidence_answers: int
    top_questions: list[MetricPoint]
    query_volume_over_time: list[MetricPoint]
    latency_over_time: list[MetricPoint]
    retrieval_score_distribution: list[MetricPoint]
    documents_by_chunk_count: list[MetricPoint]
    answer_confidence_trends: list[MetricPoint]
