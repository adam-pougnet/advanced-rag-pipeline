from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from fastapi import UploadFile


@dataclass(frozen=True)
class ParsedPage:
    page_number: Optional[int]
    text: str


SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md", ".markdown", ".docx"}


async def save_upload_file(upload_file: UploadFile, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("wb") as out_file:
        while chunk := await upload_file.read(1024 * 1024):
            out_file.write(chunk)


def parse_file(path: Path) -> list[ParsedPage]:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return parse_pdf(path)
    if suffix in {".txt", ".md", ".markdown"}:
        return [ParsedPage(page_number=None, text=path.read_text(encoding="utf-8", errors="ignore"))]
    if suffix == ".docx":
        return parse_docx(path)
    raise ValueError(f"Unsupported file type: {suffix}")


def parse_pdf(path: Path) -> list[ParsedPage]:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    pages: list[ParsedPage] = []
    for idx, page in enumerate(reader.pages, start=1):
        pages.append(ParsedPage(page_number=idx, text=page.extract_text() or ""))
    return pages


def parse_docx(path: Path) -> list[ParsedPage]:
    from docx import Document as DocxDocument

    doc = DocxDocument(str(path))
    text = "\n".join(paragraph.text for paragraph in doc.paragraphs)
    return [ParsedPage(page_number=None, text=text)]


def extension_for(filename: str) -> str:
    return Path(filename).suffix.lower()
