from __future__ import annotations

import time

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import QueryCitation, QueryLog
from app.schemas.query import QueryRequest, QueryResponse, RetrievalDebug
from app.services.citation_service import CitationService
from app.services.generation_service import GenerationService
from app.services.reranking_service import RerankingService
from app.services.retrieval_service import RetrievalService


class QueryPipeline:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.retrieval_service = RetrievalService()
        self.reranking_service = RerankingService()
        self.generation_service = GenerationService()
        self.citation_service = CitationService()

    def answer(self, db: Session, request: QueryRequest) -> QueryResponse:
        started = time.perf_counter()
        candidate_limit = max(self.settings.candidate_top_k, (request.top_k or self.settings.context_top_k) * 3)
        retrieval = self.retrieval_service.retrieve(db, request.question, candidate_limit)
        reranked = self.reranking_service.rerank(
            retrieval.rewritten_query,
            retrieval.merged_results,
            top_k=self.settings.rerank_top_k,
        )
        context_limit = request.top_k or self.settings.context_top_k
        contexts = reranked[:context_limit]

        generation = self.generation_service.generate(request.question, contexts)
        citations = self.citation_service.build_citations(contexts)
        coverage = self.citation_service.citation_coverage(generation.answer)
        top_score = contexts[0].rerank_score or contexts[0].final_score if contexts else 0.0
        confidence = round(min(1.0, (top_score * 0.72) + (coverage * 0.28)), 3)
        low_confidence = confidence < self.settings.low_confidence_threshold
        latency_ms = int((time.perf_counter() - started) * 1000)

        query_log = QueryLog(
            question=request.question,
            rewritten_query=retrieval.rewritten_query,
            answer=generation.answer,
            latency_ms=latency_ms,
            retrieval_latency_ms=retrieval.latency_ms,
            generation_latency_ms=generation.latency_ms,
            top_score=top_score,
            confidence_score=confidence,
            citation_count=len(citations),
            citation_coverage=coverage,
            low_confidence=low_confidence,
        )
        db.add(query_log)
        db.flush()
        for citation in citations:
            db.add(
                QueryCitation(
                    query_log_id=query_log.id,
                    chunk_id=citation.chunk_id,
                    citation_number=citation.id,
                    score=citation.score,
                )
            )
        db.commit()

        debug = None
        if request.include_debug:
            debug = RetrievalDebug(
                query=request.question,
                rewritten_query=retrieval.rewritten_query,
                vector_results=retrieval.vector_results,
                bm25_results=retrieval.bm25_results,
                merged_results=retrieval.merged_results,
                reranked_results=reranked,
                latency_ms=retrieval.latency_ms,
            )

        return QueryResponse(
            answer=generation.answer,
            citations=citations,
            confidence_score=confidence,
            low_confidence=low_confidence,
            retrieval_debug=debug,
        )
