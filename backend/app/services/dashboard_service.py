from __future__ import annotations

from collections import Counter, defaultdict
from statistics import mean

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.db.models import Chunk, Document, EvaluationRun, QueryLog
from app.schemas.dashboard import DashboardMetrics, MetricPoint


class DashboardService:
    def metrics(self, db: Session) -> DashboardMetrics:
        documents = db.query(Document).all()
        chunks = db.query(Chunk).all()
        query_logs = db.query(QueryLog).order_by(QueryLog.created_at.asc()).all()

        uploaded_documents = len(documents)
        chunks_created = len(chunks)
        average_chunk_length = mean([chunk.char_count for chunk in chunks]) if chunks else 0
        average_retrieval_latency = mean([log.retrieval_latency_ms for log in query_logs]) if query_logs else 0
        average_generation_latency = mean([log.generation_latency_ms for log in query_logs]) if query_logs else 0
        retrieval_confidence = mean([log.confidence_score for log in query_logs]) if query_logs else 0
        citation_coverage = mean([log.citation_coverage for log in query_logs]) * 100 if query_logs else 0

        return DashboardMetrics(
            uploaded_documents=uploaded_documents,
            processing_documents=sum(1 for doc in documents if doc.status == "processing"),
            failed_documents=sum(1 for doc in documents if doc.status == "failed"),
            chunks_created=chunks_created,
            average_chunk_length=round(average_chunk_length, 1),
            average_retrieval_latency_ms=round(average_retrieval_latency, 1),
            average_generation_latency_ms=round(average_generation_latency, 1),
            total_query_count=len(query_logs),
            retrieval_confidence_score=round(retrieval_confidence, 3),
            citation_coverage_percentage=round(citation_coverage, 1),
            low_confidence_answers=sum(1 for log in query_logs if log.low_confidence),
            top_questions=self._top_questions(query_logs),
            query_volume_over_time=self._query_volume(query_logs),
            latency_over_time=self._latency_over_time(query_logs),
            retrieval_score_distribution=self._score_distribution(query_logs),
            documents_by_chunk_count=self._documents_by_chunk_count(documents),
            answer_confidence_trends=self._confidence_trend(query_logs),
        )

    def latest_evaluation_summary(self, db: Session) -> dict[str, float]:
        run = db.query(EvaluationRun).order_by(EvaluationRun.created_at.desc()).first()
        if not run:
            return {}
        return {
            "avg_precision": run.avg_precision,
            "source_hit_rate": run.source_hit_rate,
            "avg_hallucination_risk": run.avg_hallucination_risk,
            "avg_answer_similarity": run.avg_answer_similarity,
        }

    def _top_questions(self, logs: list[QueryLog]) -> list[MetricPoint]:
        counts = Counter(log.question for log in logs)
        return [MetricPoint(label=question[:80], value=count) for question, count in counts.most_common(5)]

    def _query_volume(self, logs: list[QueryLog]) -> list[MetricPoint]:
        by_day: defaultdict[str, int] = defaultdict(int)
        for log in logs:
            by_day[log.created_at.strftime("%b %d")] += 1
        return [MetricPoint(label=label, value=value) for label, value in by_day.items()]

    def _latency_over_time(self, logs: list[QueryLog]) -> list[MetricPoint]:
        by_day: defaultdict[str, list[int]] = defaultdict(list)
        for log in logs:
            by_day[log.created_at.strftime("%b %d")].append(log.latency_ms)
        return [MetricPoint(label=label, value=round(mean(values), 1)) for label, values in by_day.items()]

    def _confidence_trend(self, logs: list[QueryLog]) -> list[MetricPoint]:
        by_day: defaultdict[str, list[float]] = defaultdict(list)
        for log in logs:
            by_day[log.created_at.strftime("%b %d")].append(log.confidence_score)
        return [MetricPoint(label=label, value=round(mean(values), 3)) for label, values in by_day.items()]

    def _score_distribution(self, logs: list[QueryLog]) -> list[MetricPoint]:
        buckets = {"0.0-0.2": 0, "0.2-0.4": 0, "0.4-0.6": 0, "0.6-0.8": 0, "0.8-1.0": 0}
        for log in logs:
            score = log.confidence_score
            if score < 0.2:
                buckets["0.0-0.2"] += 1
            elif score < 0.4:
                buckets["0.2-0.4"] += 1
            elif score < 0.6:
                buckets["0.4-0.6"] += 1
            elif score < 0.8:
                buckets["0.6-0.8"] += 1
            else:
                buckets["0.8-1.0"] += 1
        return [MetricPoint(label=label, value=value) for label, value in buckets.items()]

    def _documents_by_chunk_count(self, documents: list[Document]) -> list[MetricPoint]:
        return [MetricPoint(label=document.name[:32], value=document.chunk_count) for document in documents[:10]]
