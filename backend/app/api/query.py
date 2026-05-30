from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import QueryLog
from app.schemas.query import QueryHistoryItem, QueryRequest, QueryResponse
from app.services.query_pipeline import QueryPipeline


router = APIRouter(tags=["query"])
query_pipeline = QueryPipeline()


@router.post("/query", response_model=QueryResponse)
def query_documents(request: QueryRequest, db: Session = Depends(get_db)) -> QueryResponse:
    return query_pipeline.answer(db, request)


@router.get("/query/history", response_model=list[QueryHistoryItem])
def query_history(limit: int = 25, db: Session = Depends(get_db)) -> list[QueryLog]:
    return db.query(QueryLog).order_by(QueryLog.created_at.desc()).limit(limit).all()
