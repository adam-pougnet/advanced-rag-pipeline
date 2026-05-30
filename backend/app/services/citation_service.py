from __future__ import annotations

import re

from app.schemas.query import Citation, RetrievalResult


CITATION_RE = re.compile(r"\[(\d+)\]")
SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")


class CitationService:
    def build_citations(self, contexts: list[RetrievalResult]) -> list[Citation]:
        citations: list[Citation] = []
        for idx, context in enumerate(contexts, start=1):
            citations.append(
                Citation(
                    id=idx,
                    chunk_id=context.chunk_id,
                    document_id=context.document_id,
                    document_name=context.document_name,
                    page_number=context.page_number,
                    section_title=context.section_title,
                    chunk_text=context.chunk_text,
                    score=context.rerank_score or context.final_score,
                )
            )
        return citations

    def citation_coverage(self, answer: str) -> float:
        segments = [sentence.strip() for sentence in SENTENCE_RE.split(answer) if sentence.strip()]
        factual_count = 0
        cited_count = 0
        for index, sentence in enumerate(segments):
            if not any(char.isalpha() for char in sentence):
                continue
            factual_count += 1
            next_segment_is_citation = index + 1 < len(segments) and bool(CITATION_RE.fullmatch(segments[index + 1]))
            if CITATION_RE.search(sentence) or next_segment_is_citation:
                cited_count += 1
        if not factual_count:
            return 0.0
        return cited_count / factual_count

    def referenced_citation_ids(self, answer: str) -> set[int]:
        return {int(match) for match in CITATION_RE.findall(answer)}
