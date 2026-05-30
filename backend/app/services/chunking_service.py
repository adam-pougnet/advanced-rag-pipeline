from __future__ import annotations

import re
from dataclasses import dataclass
from hashlib import sha1
from typing import Optional

from app.core.config import get_settings
from app.utils.file_parsing import ParsedPage
from app.utils.text_cleaning import clean_text, heading_text, is_probable_heading, simple_tokenize


SENTENCE_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9])")


@dataclass(frozen=True)
class TextChunk:
    chunk_index: int
    text: str
    page_number: Optional[int]
    section_title: Optional[str]
    parent_id: Optional[str]
    token_count: int
    char_count: int


@dataclass(frozen=True)
class Segment:
    text: str
    page_number: Optional[int]
    section_title: Optional[str]


class ChunkingService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def chunk_pages(self, pages: list[ParsedPage]) -> list[TextChunk]:
        segments: list[Segment] = []
        for page in pages:
            segments.extend(self._segments_from_page(page))

        chunks: list[TextChunk] = []
        current: list[Segment] = []
        current_chars = 0

        for segment in self._split_oversized_segments(segments):
            if current and current_chars + len(segment.text) > self.settings.chunk_target_chars:
                chunks.append(self._make_chunk(len(chunks), current))
                current = self._overlap_segments(current)
                current_chars = sum(len(item.text) for item in current)

            current.append(segment)
            current_chars += len(segment.text)

        if current:
            chunks.append(self._make_chunk(len(chunks), current))

        return chunks

    def _segments_from_page(self, page: ParsedPage) -> list[Segment]:
        text = clean_text(page.text)
        if not text:
            return []

        segments: list[Segment] = []
        section_title: Optional[str] = None
        paragraph: list[str] = []

        def flush_paragraph() -> None:
            nonlocal paragraph
            if paragraph:
                joined = " ".join(paragraph).strip()
                if joined:
                    segments.append(Segment(joined, page.page_number, section_title))
                paragraph = []

        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line:
                flush_paragraph()
                continue

            if is_probable_heading(line):
                flush_paragraph()
                section_title = heading_text(line)
                continue

            paragraph.append(line)

        flush_paragraph()
        return segments

    def _split_oversized_segments(self, segments: list[Segment]) -> list[Segment]:
        split_segments: list[Segment] = []
        for segment in segments:
            if len(segment.text) <= self.settings.chunk_target_chars:
                split_segments.append(segment)
                continue

            sentences = SENTENCE_RE.split(segment.text)
            buffer: list[str] = []
            size = 0
            for sentence in sentences:
                if buffer and size + len(sentence) > self.settings.chunk_target_chars:
                    split_segments.append(Segment(" ".join(buffer), segment.page_number, segment.section_title))
                    buffer = []
                    size = 0
                buffer.append(sentence)
                size += len(sentence)
            if buffer:
                split_segments.append(Segment(" ".join(buffer), segment.page_number, segment.section_title))
        return split_segments

    def _overlap_segments(self, segments: list[Segment]) -> list[Segment]:
        overlap: list[Segment] = []
        size = 0
        for segment in reversed(segments):
            if size >= self.settings.chunk_overlap_chars:
                break
            overlap.insert(0, segment)
            size += len(segment.text)
        return overlap

    def _make_chunk(self, index: int, segments: list[Segment]) -> TextChunk:
        text = "\n\n".join(segment.text for segment in segments).strip()
        first = segments[0]
        parent_source = f"{first.page_number or 'doc'}:{first.section_title or 'root'}"
        parent_id = sha1(parent_source.encode("utf-8")).hexdigest()[:16]
        return TextChunk(
            chunk_index=index,
            text=text,
            page_number=first.page_number,
            section_title=first.section_title,
            parent_id=parent_id,
            token_count=len(simple_tokenize(text)),
            char_count=len(text),
        )
