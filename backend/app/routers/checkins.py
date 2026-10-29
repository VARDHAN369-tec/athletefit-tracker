from datetime import date, timedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..database import get_db
from ..deps import current_athlete
from ..models.athlete import Athlete
from ..models.checkin import DailyCheckin
from ..schemas.checkin import CheckinIn
from ..calculations.readiness import calculate_readiness
from ..calculations.recovery import calculate_recovery

router = APIRouter(prefix="/api/checkins", tags=["checkins"])

@router.post("")
def create_checkin(
    body: CheckinIn,
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    values = body.model_dump()
    readiness_res = calculate_readiness(values)
    recovery_res = calculate_recovery(values)

    today_date = date.today()
    existing = db.scalar(
        select(DailyCheckin).where(
            DailyCheckin.athlete_id == athlete.id,
            DailyCheckin.date == today_date,
        )
    )

    if existing:
        for k, v in values.items():
            setattr(existing, k, v)
        row = existing
    else:
        row = DailyCheckin(athlete_id=athlete.id, date=today_date, **values)
        db.add(row)

    row.readiness_score = readiness_res["score"]
    row.recovery_score = recovery_res["score"]
    db.commit()
    db.refresh(row)

    return {
        "id": row.id,
        "date": str(row.date),
        "readiness": readiness_res,
        "recovery": recovery_res,
    }

@router.get("/today")
def get_today_checkin(
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    row = db.scalar(
        select(DailyCheckin).where(
            DailyCheckin.athlete_id == athlete.id,
            DailyCheckin.date == date.today(),
        )
    )
    if not row:
        return {"status": "checkin_required", "checkin": None}

    readiness_res = calculate_readiness({
        c.name: getattr(row, c.name) for c in row.__table__.columns
    })
    recovery_res = calculate_recovery({
        c.name: getattr(row, c.name) for c in row.__table__.columns
    })

    return {
        "status": "ok",
        "checkin": {c.name: getattr(row, c.name) for c in row.__table__.columns},
        "readiness": readiness_res,
        "recovery": recovery_res,
    }

@router.get("/history")
def get_checkin_history(
    days: int = Query(7, ge=1, le=90),
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    start_date = date.today() - timedelta(days=days - 1)
    rows = db.scalars(
        select(DailyCheckin)
        .where(DailyCheckin.athlete_id == athlete.id, DailyCheckin.date >= start_date)
        .order_by(DailyCheckin.date.asc())
    ).all()

    return [
        {
            "id": r.id,
            "date": str(r.date),
            "readiness": r.readiness_score,
            "recovery": r.recovery_score,
            "sleep_hours": r.sleep_hours,
            "sleep_quality": r.sleep_quality,
            "energy": r.energy,
            "soreness": r.soreness,
            "stress": r.stress,
            "mood": r.mood,
        }
        for r in rows
    ]
