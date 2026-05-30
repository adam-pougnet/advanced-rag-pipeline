from __future__ import annotations

import time
from dataclasses import dataclass

import httpx

from app.core.config import get_settings
from app.schemas.query import RetrievalResult
from app.utils.text_cleaning import simple_tokenize


SYSTEM_PROMPT = """You are a document-grounded AI assistant. Answer the user's question using only the provided context. If the answer is not clearly supported by the context, say that the available documents do not contain enough information. Every factual claim should be backed by a citation. Do not invent details, policies, numbers, dates, or names."""


@dataclass(frozen=True)
class GenerationOutput:
    answer: str
    latency_ms: int


class GenerationService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self._openai_client = None

    def generate(self, question: str, contexts: list[RetrievalResult]) -> GenerationOutput:
        started = time.perf_counter()
        if not contexts:
            return GenerationOutput(
                answer="The available documents do not contain enough information to answer this question.",
                latency_ms=int((time.perf_counter() - started) * 1000),
            )

        provider = self.settings.generation_provider.lower()
        if provider == "openai" and self.settings.openai_api_key:
            answer = self._generate_openai(question, contexts)
        elif provider == "ollama":
            answer = self._generate_ollama(question, contexts)
        else:
            answer = self._generate_extractive(question, contexts)

        return GenerationOutput(answer=answer, latency_ms=int((time.perf_counter() - started) * 1000))

    def _generate_openai(self, question: str, contexts: list[RetrievalResult]) -> str:
        if self._openai_client is None:
            from openai import OpenAI

            self._openai_client = OpenAI(api_key=self.settings.openai_api_key)

        response = self._openai_client.chat.completions.create(
            model=self.settings.openai_chat_model,
            temperature=0.1,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": self._build_prompt(question, contexts)},
            ],
        )
        return response.choices[0].message.content or ""

    def _generate_ollama(self, question: str, contexts: list[RetrievalResult]) -> str:
        payload = {
            "model": self.settings.ollama_model,
            "stream": False,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": self._build_prompt(question, contexts)},
            ],
        }
        response = httpx.post(f"{self.settings.ollama_base_url}/api/chat", json=payload, timeout=60)
        response.raise_for_status()
        return response.json()["message"]["content"]

    def _generate_extractive(self, question: str, contexts: list[RetrievalResult]) -> str:
        query_tokens = set(simple_tokenize(question))
        sentence_scores: list[tuple[float, str, int]] = []
        for citation_id, context in enumerate(contexts, start=1):
            sentences = self._split_sentences(context.chunk_text)
            for sentence in sentences:
                tokens = set(simple_tokenize(sentence))
                if not tokens:
                    continue
                lexical = len(query_tokens & tokens) / max(len(query_tokens), 1)
                score = lexical + 0.35 * (context.rerank_score or context.final_score)
                sentence_scores.append((score, sentence, citation_id))

        sentence_scores.sort(key=lambda item: item[0], reverse=True)
        selected: list[tuple[str, int]] = []
        used_citations: set[int] = set()
        for score, sentence, citation_id in sentence_scores:
            if score <= 0.08:
                continue
            if citation_id in used_citations and len(selected) >= 2:
                continue
            selected.append((sentence.rstrip(". "), citation_id))
            used_citations.add(citation_id)
            if len(selected) >= 4:
                break

        if not selected:
            return "The available documents do not contain enough information to answer this question."
        return " ".join(f"{sentence} [{citation_id}]." for sentence, citation_id in selected)

    def _build_prompt(self, question: str, contexts: list[RetrievalResult]) -> str:
        blocks = self._context_blocks(contexts)
        return (
            "Question:\n"
            f"{question}\n\n"
            "Context chunks:\n"
            f"{blocks}\n\n"
            "Return a concise answer with inline citations like [1]."
        )

    def _context_blocks(self, contexts: list[RetrievalResult]) -> str:
        nodes = self._llamaindex_nodes(contexts)
        if nodes:
            return "\n\n".join(
                f"[{idx}] {node.node.metadata.get('document_name')} page {node.node.metadata.get('page_number') or 'n/a'}, "
                f"{node.node.metadata.get('section_title') or 'Untitled'}\n{node.node.text}"
                for idx, node in enumerate(nodes, start=1)
            )
        return "\n\n".join(
            f"[{idx}] {context.document_name} page {context.page_number or 'n/a'}, {context.section_title or 'Untitled'}\n{context.chunk_text}"
            for idx, context in enumerate(contexts, start=1)
        )

    def _llamaindex_nodes(self, contexts: list[RetrievalResult]):
        try:
            from llama_index.core.schema import NodeWithScore, TextNode
        except Exception:
            return []

        return [
            NodeWithScore(
                node=TextNode(
                    text=context.chunk_text,
                    metadata={
                        "document_name": context.document_name,
                        "page_number": context.page_number,
                        "section_title": context.section_title,
                    },
                ),
                score=context.rerank_score or context.final_score,
            )
            for context in contexts
        ]

    def _split_sentences(self, text: str) -> list[str]:
        import re

        pieces = re.split(r"(?<=[.!?])\s+", text.strip())
        return [piece.strip() for piece in pieces if 40 <= len(piece.strip()) <= 450]
