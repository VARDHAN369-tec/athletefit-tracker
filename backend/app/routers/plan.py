from datetime import date, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..database import get_db
from ..deps import current_athlete
from ..models.athlete import Athlete
from ..models.checkin import DailyCheckin
from ..models.running import RunningActivity
from ..models.workout_plan import WorkoutPlan
from ..models.meal import MealTemplate
from ..calculations.fatigue import calculate_fatigue_risk
from ..calculations.nutrition import calculate_daily_nutrition
from ..rules.running_workout_rules import recommend_running_workout
from ..rules.nutrition_rules import recommend_nutrition_plan
from ..rules.recovery_rules import recommend_recovery_actions
from .hydration import get_today_hydration_dict

router = APIRouter(prefix="/api/plan", tags=["plan"])

def serialize_plan_obj(plan: WorkoutPlan | None) -> dict | None:
    if not plan:
        return None
    return {
        "id": plan.id,
        "name": plan.name,
        "workout_type": plan.workout_type,
        "goal": plan.goal,
        "difficulty": plan.difficulty,
        "duration_minutes": plan.duration_minutes,
        "distance_km": plan.distance_km,
        "warmup": plan.warmup,
        "main_workout": plan.main_workout,
        "cooldown": plan.cooldown,
        "target_rpe": plan.target_rpe,
        "description": plan.description,
    }

@router.get("/today")
def get_today_plan(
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

    # Fetch last 2 check-ins for fatigue trend comparison
    checkins_history = db.scalars(
        select(DailyCheckin)
        .where(DailyCheckin.athlete_id == athlete.id)
        .order_by(DailyCheckin.date.desc())
        .limit(2)
    ).all()

    # Fetch recent 7-day activities
    activities_7d = db.scalars(
        select(RunningActivity)
        .where(
            RunningActivity.athlete_id == athlete.id,
            RunningActivity.date >= (today_date - timedelta(days=6)),
        )
        .order_by(RunningActivity.date.desc())
    ).all()

    fatigue_res = calculate_fatigue_risk(checkins_history, activities_7d)
    all_plans = db.scalars(select(WorkoutPlan)).all()
    workout_rec = recommend_running_workout(checkin, fatigue_res, all_plans, activities_7d, athlete)

    # Nutrition totals & recommendations
    nutrition = calculate_daily_nutrition(db, athlete.id, today_date)
    all_templates = db.scalars(select(MealTemplate)).all()
    today_load = sum(float(a.duration_minutes or 0) * float(a.rpe or 0) for a in activities_7d if a.date == today_date)
    nutrition_recs = recommend_nutrition_plan(athlete, nutrition, all_templates, today_load)

    # Hydration status & recovery guidance
    hydration = get_today_hydration_dict(athlete, db)
    recovery_recs = recommend_recovery_actions(checkin, hydration, fatigue_res)

    safety_alerts = []
    if workout_rec.get("status") == "safety" and workout_rec.get("safety_warning"):
        safety_alerts.append(workout_rec["safety_warning"])
    if workout_rec.get("reason"):
        if "contraindicated" in workout_rec["reason"] or "pain" in workout_rec["reason"].lower():
            safety_alerts.append(workout_rec["reason"])

    from ..services.daily_schedule_service import get_or_generate_plan
    daily_schedule = get_or_generate_plan(db, athlete.id, today_date)

    return {
        "status": workout_rec["status"],
        "workout": serialize_plan_obj(workout_rec.get("plan")),
        "workout_status": workout_rec["status"],
        "workout_reason": workout_rec["reason"],
        "workout_recommendation": workout_rec["recommendation"],
        "workout_priority": workout_rec["priority"],
        "fatigue": fatigue_res,
        "nutrition": nutrition,
        "hydration": hydration,
        "recommendations": nutrition_recs,
        "recovery_recommendations": recovery_recs,
        "safety_alerts": safety_alerts,
        "source_metrics": workout_rec.get("source_metrics", {}),
        "daily_schedule": daily_schedule,
    }
