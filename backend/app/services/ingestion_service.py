from __future__ import annotations

import uuid
from datetime import datetime
from pathlib import Path

from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.database import SessionLocal
from app.db.models import Chunk, Document
from app.services.chunking_service import ChunkingService
from app.services.embedding_service import EmbeddingService
from app.services.vector_store_service import VectorStoreService
from app.utils.file_parsing import SUPPORTED_EXTENSIONS, extension_for, parse_file, save_upload_file
from app.utils.text_cleaning import clean_text


class IngestionService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.chunking_service = ChunkingService()
        self.embedding_service = EmbeddingService()
        self.vector_store = VectorStoreService()

    async def create_upload(self, db: Session, file: UploadFile) -> Document:
        if not file.filename:
            raise HTTPException(status_code=400, detail="Uploaded file must have a filename.")
        extension = extension_for(file.filename)
        if extension not in SUPPORTED_EXTENSIONS:
            raise HTTPException(status_code=400, detail=f"Unsupported file type: {extension}")

        document_id = str(uuid.uuid4())
        safe_name = "".join(char if char.isalnum() or char in {".", "-", "_"} else "_" for char in file.filename)
        upload_dir = Path(self.settings.upload_dir)
        file_path = upload_dir / f"{document_id}-{safe_name}"
        await save_upload_file(file, file_path)

        max_bytes = self.settings.max_upload_mb * 1024 * 1024
        if file_path.stat().st_size > max_bytes:
            file_path.unlink(missing_ok=True)
            raise HTTPException(status_code=413, detail=f"File exceeds {self.settings.max_upload_mb} MB limit.")

        document = Document(
            id=document_id,
            name=file.filename,
            file_type=extension.lstrip("."),
            file_path=str(file_path),
            status="processing",
        )
        db.add(document)
        db.commit()
        db.refresh(document)
        return document

    def process_document_task(self, document_id: str) -> None:
        db = SessionLocal()
        try:
            self.process_document(db, document_id)
        finally:
            db.close()

    def process_document(self, db: Session, document_id: str) -> Document:
        document = db.get(Document, document_id)
        if document is None:
            raise ValueError(f"Document not found: {document_id}")

        try:
            pages = parse_file(Path(document.file_path))
            cleaned_pages = [
                type(page)(page_number=page.page_number, text=clean_text(page.text))
                for page in pages
                if clean_text(page.text)
            ]
            chunks = self.chunking_service.chunk_pages(cleaned_pages)

            db.query(Chunk).filter(Chunk.document_id == document.id).delete()
            self.vector_store.delete_document(document.id)

            chunk_rows: list[Chunk] = []
            for chunk in chunks:
                row = Chunk(
                    id=str(uuid.uuid4()),
                    document_id=document.id,
                    parent_id=chunk.parent_id,
                    chunk_index=chunk.chunk_index,
                    text=chunk.text,
                    page_number=chunk.page_number,
                    section_title=chunk.section_title,
                    token_count=chunk.token_count,
                    char_count=chunk.char_count,
                )
                db.add(row)
                chunk_rows.append(row)
            db.flush()

            embeddings = self.embedding_service.embed_texts([chunk.text for chunk in chunk_rows])
            self.vector_store.upsert_chunks(
                ids=[chunk.id for chunk in chunk_rows],
                texts=[chunk.text for chunk in chunk_rows],
                embeddings=embeddings,
                metadatas=[
                    {
                        "document_id": document.id,
                        "document_name": document.name,
                        "page_number": chunk.page_number if chunk.page_number is not None else "",
                        "section_title": chunk.section_title or "",
                        "chunk_index": chunk.chunk_index,
                    }
                    for chunk in chunk_rows
                ],
            )

            document.status = "ready"
            document.chunk_count = len(chunk_rows)
            document.error_message = None
            document.processed_at = datetime.utcnow()
            db.commit()
            db.refresh(document)
            return document
        except Exception as exc:
            db.rollback()
            document = db.get(Document, document_id)
            if document:
                document.status = "failed"
                document.error_message = str(exc)
                db.commit()
            raise
