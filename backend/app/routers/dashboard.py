from datetime import date
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..database import get_db
from ..deps import current_athlete
from ..models.athlete import Athlete
from ..models.checkin import DailyCheckin
from ..models.running import RunningActivity
from ..calculations.readiness import calculate_readiness
from ..calculations.recovery import calculate_recovery
from ..calculations.running import running_metrics
from .plan import get_today_plan

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])

@router.get("/today")
def get_dashboard_today(
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    today_date = date.today()
    checkin = db.scalar(
        select(DailyCheckin).where(
            DailyCheckin.athlete_id == athlete.id,
            DailyCheckin.date == today_date,
        )
    )

    today_acts = db.scalars(
        select(RunningActivity).where(
            RunningActivity.athlete_id == athlete.id,
            RunningActivity.date == today_date,
        )
    ).all()

    plan = get_today_plan(athlete, db)

    readiness_data = None
    recovery_data = None
    if checkin:
        readiness_data = calculate_readiness({
            c.name: getattr(checkin, c.name) for c in checkin.__table__.columns
        })
        recovery_data = calculate_recovery({
            c.name: getattr(checkin, c.name) for c in checkin.__table__.columns
        })

    return {
        "athlete": {
            "id": athlete.id,
            "name": athlete.name,
            "sport": athlete.sport,
            "weight_kg": athlete.weight_kg,
            "running_goal": athlete.running_goal,
            "running_event": athlete.running_event,
        },
        "status": "ok" if checkin else "checkin_required",
        "readiness": readiness_data,
        "recovery": recovery_data,
        "sleep": {
            "hours": checkin.sleep_hours if checkin else None,
            "quality": checkin.sleep_quality if checkin else None,
        },
        "energy": checkin.energy if checkin else None,
        "running": running_metrics(today_acts),
        "nutrition": plan["nutrition"],
        "hydration": plan["hydration"],
        "fatigue": plan["fatigue"],
        "workout_recommendation": plan["workout"],
        "workout_reason": plan["workout_reason"],
        "safety_alerts": plan["safety_alerts"],
        "recommendations": plan["recommendations"],
        "plan": plan,
        "daily_schedule": plan.get("daily_schedule"),
    }
