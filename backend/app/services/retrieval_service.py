from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Optional

from rank_bm25 import BM25Okapi
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import Chunk, Document
from app.schemas.query import RetrievalResult
from app.services.embedding_service import EmbeddingService
from app.services.vector_store_service import VectorHit, VectorStoreService
from app.utils.text_cleaning import normalize_query, simple_tokenize


@dataclass
class HybridRetrievalOutput:
    rewritten_query: str
    vector_results: list[RetrievalResult]
    bm25_results: list[RetrievalResult]
    merged_results: list[RetrievalResult]
    latency_ms: int


class RetrievalService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.embedding_service = EmbeddingService()
        self.vector_store = VectorStoreService()

    def retrieve(self, db: Session, query: str, top_k: Optional[int] = None) -> HybridRetrievalOutput:
        started = time.perf_counter()
        rewritten_query = normalize_query(query)
        limit = top_k or self.settings.candidate_top_k

        vector_results = self._vector_search(rewritten_query, limit)
        bm25_results = self._bm25_search(db, rewritten_query, limit)
        merged_results = self._merge_results(vector_results, bm25_results)[:limit]

        return HybridRetrievalOutput(
            rewritten_query=rewritten_query,
            vector_results=vector_results,
            bm25_results=bm25_results,
            merged_results=merged_results,
            latency_ms=int((time.perf_counter() - started) * 1000),
        )

    def _vector_search(self, query: str, top_k: int) -> list[RetrievalResult]:
        embedding = self.embedding_service.embed_query(query)
        hits = self.vector_store.query(embedding, top_k)
        return [self._from_vector_hit(hit) for hit in hits]

    def _bm25_search(self, db: Session, query: str, top_k: int) -> list[RetrievalResult]:
        rows = (
            db.query(Chunk, Document)
            .join(Document, Chunk.document_id == Document.id)
            .filter(Document.status == "ready")
            .all()
        )
        if not rows:
            return []

        corpus_tokens = [simple_tokenize(chunk.text) for chunk, _ in rows]
        query_tokens = simple_tokenize(query)
        if not any(corpus_tokens) or not query_tokens:
            return []

        bm25 = BM25Okapi(corpus_tokens)
        scores = bm25.get_scores(query_tokens)
        max_score = float(max(scores)) if len(scores) else 0.0
        ranked = sorted(enumerate(scores), key=lambda item: item[1], reverse=True)[:top_k]

        results: list[RetrievalResult] = []
        for idx, raw_score in ranked:
            if raw_score <= 0:
                continue
            chunk, document = rows[idx]
            keyword_score = float(raw_score) / max_score if max_score > 0 else 0.0
            results.append(
                RetrievalResult(
                    chunk_id=chunk.id,
                    document_id=document.id,
                    document_name=document.name,
                    page_number=chunk.page_number,
                    section_title=chunk.section_title,
                    chunk_text=chunk.text,
                    keyword_score=keyword_score,
                    final_score=keyword_score,
                )
            )
        return results

    def _merge_results(self, vector_results: list[RetrievalResult], bm25_results: list[RetrievalResult]) -> list[RetrievalResult]:
        by_chunk: dict[str, RetrievalResult] = {}

        for result in vector_results:
            by_chunk[result.chunk_id] = result.model_copy()
        for result in bm25_results:
            existing = by_chunk.get(result.chunk_id)
            if existing:
                existing.keyword_score = max(existing.keyword_score, result.keyword_score)
            else:
                by_chunk[result.chunk_id] = result.model_copy()

        merged = list(by_chunk.values())
        for result in merged:
            result.final_score = (
                self.settings.vector_weight * result.vector_score
                + self.settings.keyword_weight * result.keyword_score
            )
        return sorted(merged, key=lambda item: item.final_score, reverse=True)

    def _from_vector_hit(self, hit: VectorHit) -> RetrievalResult:
        metadata = hit.metadata
        page_number = metadata.get("page_number")
        return RetrievalResult(
            chunk_id=hit.chunk_id,
            document_id=str(metadata.get("document_id", "")),
            document_name=str(metadata.get("document_name", "")),
            page_number=int(page_number) if page_number not in {None, ""} else None,
            section_title=metadata.get("section_title") or None,
            chunk_text=hit.text,
            vector_score=hit.score,
            final_score=hit.score,
        )
