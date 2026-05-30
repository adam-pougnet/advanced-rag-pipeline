from __future__ import annotations

import math
from hashlib import sha1
from typing import Optional

from app.core.config import get_settings
from app.schemas.query import RetrievalResult
from app.utils.text_cleaning import simple_tokenize


class RerankingService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self._cross_encoder = None

    def rerank(self, query: str, candidates: list[RetrievalResult], top_k: Optional[int] = None) -> list[RetrievalResult]:
        if not candidates:
            return []

        unique_candidates = self._deduplicate(candidates)
        provider = self.settings.reranker_provider.lower()
        if provider in {"cross-encoder", "cross_encoder"}:
            scored = self._cross_encoder_rerank(query, unique_candidates)
        else:
            scored = self._heuristic_rerank(query, unique_candidates)

        scored = sorted(scored, key=lambda item: item.rerank_score or 0, reverse=True)
        limit = top_k or self.settings.rerank_top_k
        return scored[:limit]

    def _deduplicate(self, candidates: list[RetrievalResult]) -> list[RetrievalResult]:
        seen: set[str] = set()
        unique: list[RetrievalResult] = []
        for candidate in candidates:
            fingerprint = sha1(candidate.chunk_text[:700].strip().lower().encode("utf-8")).hexdigest()
            if fingerprint in seen:
                continue
            seen.add(fingerprint)
            unique.append(candidate)
        return unique

    def _cross_encoder_rerank(self, query: str, candidates: list[RetrievalResult]) -> list[RetrievalResult]:
        if self._cross_encoder is None:
            from sentence_transformers import CrossEncoder

            self._cross_encoder = CrossEncoder(self.settings.cross_encoder_model)

        pairs = [(query, candidate.chunk_text) for candidate in candidates]
        raw_scores = self._cross_encoder.predict(pairs)
        scored: list[RetrievalResult] = []
        for candidate, raw_score in zip(candidates, raw_scores):
            normalized = 1 / (1 + math.exp(-float(raw_score)))
            combined = 0.55 * normalized + 0.45 * candidate.final_score
            scored.append(candidate.model_copy(update={"rerank_score": combined, "final_score": combined}))
        return scored

    def _heuristic_rerank(self, query: str, candidates: list[RetrievalResult]) -> list[RetrievalResult]:
        query_tokens = set(simple_tokenize(query))
        scored: list[RetrievalResult] = []
        for candidate in candidates:
            chunk_tokens = set(simple_tokenize(candidate.chunk_text))
            overlap = len(query_tokens & chunk_tokens) / max(len(query_tokens), 1)
            phrase_boost = 0.15 if query.lower() in candidate.chunk_text.lower() else 0
            section_boost = 0.1 if candidate.section_title and query_tokens & set(simple_tokenize(candidate.section_title)) else 0
            relevance = min(1.0, overlap + phrase_boost + section_boost)
            combined = 0.55 * candidate.final_score + 0.45 * relevance
            scored.append(candidate.model_copy(update={"rerank_score": combined, "final_score": combined}))
        return scored
