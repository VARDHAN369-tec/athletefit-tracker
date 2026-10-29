from datetime import date, timedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..database import get_db
from ..deps import current_athlete
from ..models.athlete import Athlete
from ..models.performance import Performance
from ..schemas.performance import PerformanceIn, PerformanceOut

router = APIRouter(prefix="/api/performance", tags=["performance"])

@router.post("", response_model=PerformanceOut)
def log_performance(
    body: PerformanceIn,
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    entry = Performance(athlete_id=athlete.id, **body.model_dump())
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry

@router.get("", response_model=list[PerformanceOut])
def list_performance(
    days: int = Query(30, ge=1, le=90),
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    start_date = date.today() - timedelta(days=days - 1)
    rows = db.scalars(
        select(Performance)
        .where(Performance.athlete_id == athlete.id, Performance.date >= start_date)
        .order_by(Performance.date.desc())
    ).all()
    return rows

@router.get("/trends")
def get_performance_trends(
    metric: str | None = None,
    days: int = Query(30, ge=1, le=90),
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    start_date = date.today() - timedelta(days=days - 1)
    query = select(Performance).where(
        Performance.athlete_id == athlete.id,
        Performance.date >= start_date,
    )
    if metric:
        query = query.where(Performance.metric == metric.strip())

    rows = db.scalars(query.order_by(Performance.date.asc())).all()
    return [
        {
            "id": r.id,
            "date": str(r.date),
            "metric": r.metric,
            "value": r.value,
            "unit": r.unit,
            "notes": r.notes,
        }
        for r in rows
    ]
