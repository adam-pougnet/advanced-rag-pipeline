from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.dashboard import DashboardMetrics
from app.services.dashboard_service import DashboardService


router = APIRouter(tags=["dashboard"])
dashboard_service = DashboardService()


@router.get("/dashboard/metrics", response_model=DashboardMetrics)
def dashboard_metrics(db: Session = Depends(get_db)) -> DashboardMetrics:
    return dashboard_service.metrics(db)
