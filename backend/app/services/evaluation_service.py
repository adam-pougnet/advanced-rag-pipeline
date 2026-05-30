from __future__ import annotations

import time
from difflib import SequenceMatcher
from typing import Optional

from sqlalchemy.orm import Session

from app.db.models import EvaluationResult, EvaluationRun
from app.schemas.evaluation import EvaluationRunRead, EvaluationRunRequest
from app.schemas.query import QueryRequest
from app.services.citation_service import CitationService
from app.services.query_pipeline import QueryPipeline
from app.services.retrieval_service import RetrievalService
from app.utils.text_cleaning import simple_tokenize


class EvaluationService:
    def __init__(self) -> None:
        self.query_pipeline = QueryPipeline()
        self.retrieval_service = RetrievalService()
        self.citation_service = CitationService()

    def run(self, db: Session, request: EvaluationRunRequest) -> EvaluationRunRead:
        run = EvaluationRun(total_cases=len(request.cases))
        db.add(run)
        db.flush()

        persisted_results: list[EvaluationResult] = []
        for case in request.cases:
            started = time.perf_counter()
            retrieval = self.retrieval_service.retrieve(db, case.question, request.top_k)
            response = self.query_pipeline.answer(
                db,
                QueryRequest(question=case.question, top_k=request.top_k, include_debug=False),
            )
            latency_ms = int((time.perf_counter() - started) * 1000)

            top_results = retrieval.merged_results[: request.top_k]
            source_matches = [
                result
                for result in top_results
                if result.document_name.lower() == case.expected_source.lower()
                or case.expected_source.lower() in result.document_name.lower()
            ]
            precision = len(source_matches) / max(len(top_results), 1)
            expected_source_found = bool(source_matches)
            citation_matches = [
                citation
                for citation in response.citations
                if citation.document_name.lower() == case.expected_source.lower()
                or case.expected_source.lower() in citation.document_name.lower()
            ]
            citation_accuracy = len(citation_matches) / max(len(response.citations), 1)
            keyword_coverage = self._keyword_coverage(case.expected_keywords, response.answer, response.citations)
            answer_similarity = self._answer_similarity(case.expected_answer, response.answer)
            citation_coverage = self.citation_service.citation_coverage(response.answer)
            hallucination_risk = round(1 - min(1.0, (citation_coverage * 0.45) + (response.confidence_score * 0.35) + (keyword_coverage * 0.2)), 3)

            result = EvaluationResult(
                run_id=run.id,
                question=case.question,
                expected_source=case.expected_source,
                expected_answer=case.expected_answer,
                precision=round(precision, 3),
                expected_source_found=expected_source_found,
                citation_accuracy=round(citation_accuracy, 3),
                keyword_coverage=round(keyword_coverage, 3),
                answer_similarity=round(answer_similarity, 3),
                hallucination_risk=hallucination_risk,
                latency_ms=latency_ms,
                answer=response.answer,
            )
            db.add(result)
            persisted_results.append(result)

        if persisted_results:
            total = len(persisted_results)
            run.avg_precision = round(sum(result.precision for result in persisted_results) / total, 3)
            run.avg_keyword_coverage = round(sum(result.keyword_coverage for result in persisted_results) / total, 3)
            run.avg_answer_similarity = round(sum(result.answer_similarity for result in persisted_results) / total, 3)
            run.avg_hallucination_risk = round(sum(result.hallucination_risk for result in persisted_results) / total, 3)
            run.source_hit_rate = round(sum(1 for result in persisted_results if result.expected_source_found) / total, 3)

        db.commit()
        db.refresh(run)
        return self._to_schema(run)

    def list_results(self, db: Session, limit: int = 10) -> list[EvaluationRunRead]:
        runs = db.query(EvaluationRun).order_by(EvaluationRun.created_at.desc()).limit(limit).all()
        return [self._to_schema(run) for run in runs]

    def _keyword_coverage(self, keywords: list[str], answer: str, citations) -> float:
        if not keywords:
            return 1.0
        haystack = " ".join([answer, *[citation.chunk_text for citation in citations]]).lower()
        hits = [keyword for keyword in keywords if keyword.lower() in haystack]
        return len(hits) / len(keywords)

    def _answer_similarity(self, expected_answer: Optional[str], actual_answer: str) -> float:
        if not expected_answer:
            return 0.0
        expected_tokens = " ".join(simple_tokenize(expected_answer))
        actual_tokens = " ".join(simple_tokenize(actual_answer))
        return SequenceMatcher(None, expected_tokens, actual_tokens).ratio()

    def _to_schema(self, run: EvaluationRun) -> EvaluationRunRead:
        return EvaluationRunRead.model_validate(run, from_attributes=True)
