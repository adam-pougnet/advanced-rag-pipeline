from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.evaluation import EvaluationRunRead, EvaluationRunRequest
from app.services.evaluation_service import EvaluationService


router = APIRouter(tags=["evaluation"])
evaluation_service = EvaluationService()


@router.post("/evaluation/run", response_model=EvaluationRunRead)
def run_evaluation(request: EvaluationRunRequest, db: Session = Depends(get_db)) -> EvaluationRunRead:
    return evaluation_service.run(db, request)


@router.get("/evaluation/results", response_model=list[EvaluationRunRead])
def evaluation_results(limit: int = 10, db: Session = Depends(get_db)) -> list[EvaluationRunRead]:
    return evaluation_service.list_results(db, limit=limit)
