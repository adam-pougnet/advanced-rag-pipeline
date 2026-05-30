from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import Document
from app.schemas.document import DocumentRead
from app.services.ingestion_service import IngestionService


router = APIRouter(tags=["documents"])
ingestion_service = IngestionService()


@router.post("/documents/upload", response_model=DocumentRead)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile,
    db: Session = Depends(get_db),
) -> Document:
    document = await ingestion_service.create_upload(db, file)
    background_tasks.add_task(ingestion_service.process_document_task, document.id)
    return document


@router.get("/documents", response_model=list[DocumentRead])
def list_documents(db: Session = Depends(get_db)) -> list[Document]:
    return db.query(Document).order_by(Document.uploaded_at.desc()).all()


@router.delete("/documents/{document_id}", response_model=dict[str, str])
def delete_document(document_id: str, db: Session = Depends(get_db)) -> dict[str, str]:
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    ingestion_service.vector_store.delete_document(document_id)
    db.delete(document)
    db.commit()
    return {"status": "deleted", "document_id": document_id}
