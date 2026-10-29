from datetime import date
from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from ..database import get_db
from ..deps import current_athlete
from ..models.athlete import Athlete
from ..models.hydration import Hydration
from ..models.running import RunningActivity
from ..schemas.hydration import WaterIn, HydrationOut
from ..calculations.hydration import calculate_hydration_target_ml, calculate_hydration_status

router = APIRouter(prefix="/api/hydration", tags=["hydration"])

def get_today_hydration_dict(athlete: Athlete, db: Session) -> dict:
    today_date = date.today()
    consumed = db.scalar(
        select(func.coalesce(func.sum(Hydration.amount_ml), 0.0)).where(
            Hydration.athlete_id == athlete.id,
            Hydration.date == today_date,
        )
    ) or 0.0

    today_acts = db.scalars(
        select(RunningActivity).where(
            RunningActivity.athlete_id == athlete.id,
            RunningActivity.date == today_date,
        )
    ).all()

    run_mins = sum(float(x.duration_minutes or 0) for x in today_acts)
    avg_rpe = (sum(float(x.rpe or 0) for x in today_acts) / len(today_acts)) if today_acts else 0.0

    target = calculate_hydration_target_ml(athlete.weight_kg, run_mins, avg_rpe)
    return calculate_hydration_status(float(consumed), float(target))

@router.post("")
def add_hydration(
    body: WaterIn,
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    entry = Hydration(
        athlete_id=athlete.id,
        date=date.today(),
        amount_ml=body.amount_ml,
    )
    db.add(entry)
    db.commit()
    return get_today_hydration_dict(athlete, db)

@router.get("/today", response_model=HydrationOut)
def get_hydration_today(
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    return get_today_hydration_dict(athlete, db)
