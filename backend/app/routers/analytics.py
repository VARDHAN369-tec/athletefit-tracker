from datetime import date, timedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from ..database import get_db
from ..deps import current_athlete
from ..models.athlete import Athlete
from ..models.checkin import DailyCheckin
from ..models.running import RunningActivity
from ..models.performance import Performance
from ..models.hydration import Hydration
from ..models.meal import MealLog, MealLogItem
from ..calculations.running import calculate_pace, calculate_speed, running_metrics, running_volume_trends

router = APIRouter(prefix="/api/analytics", tags=["analytics"])

@router.get("/overview")
def get_analytics_overview(
    days: int = Query(7, ge=7, le=90),
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    start_date = date.today() - timedelta(days=days - 1)
    
    checkins = db.scalars(
        select(DailyCheckin)
        .where(DailyCheckin.athlete_id == athlete.id, DailyCheckin.date >= start_date)
        .order_by(DailyCheckin.date.asc())
    ).all()

    activities = db.scalars(
        select(RunningActivity)
        .where(RunningActivity.athlete_id == athlete.id, RunningActivity.date >= start_date)
        .order_by(RunningActivity.date.asc())
    ).all()

    benchmarks = db.scalars(
        select(Performance)
        .where(Performance.athlete_id == athlete.id, Performance.date >= start_date)
        .order_by(Performance.date.asc())
    ).all()

    readiness_series = [{"date": str(x.date), "value": x.readiness_score} for x in checkins]
    recovery_series = [{"date": str(x.date), "value": x.recovery_score} for x in checkins]
    sleep_series = [{"date": str(x.date), "value": x.sleep_hours} for x in checkins]

    volume_trends = running_volume_trends(activities, date.today())

    running_series = [
        {
            "id": a.id,
            "date": str(a.date),
            "distance_km": float(a.distance_km) if a.distance_km is not None else 0.0,
            "duration_minutes": float(a.duration_minutes) if a.duration_minutes is not None else 0.0,
            "pace": float(a.average_pace) if a.average_pace is not None else calculate_pace(a.duration_minutes, a.distance_km),
            "speed_kmh": float(a.average_speed) if a.average_speed is not None else calculate_speed(a.duration_minutes, a.distance_km),
            "training_load": round(float(a.duration_minutes or 0) * float(a.rpe or 0), 1),
            "workout_type": a.workout_type,
        }
        for a in activities
    ]

    return {
        "period_days": days,
        "readiness": readiness_series,
        "recovery": recovery_series,
        "sleep": sleep_series,
        "running": {
            "metrics": running_metrics(activities),
            "volume_trends": volume_trends,
            "activities": running_series,
        },
        "benchmarks": [
            {
                "id": b.id,
                "date": str(b.date),
                "metric": b.metric,
                "value": float(b.value),
                "unit": b.unit,
                "notes": b.notes,
            }
            for b in benchmarks
        ],
    }

@router.get("/running")
def get_analytics_running(
    days: int = Query(7, ge=7, le=90),
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    overview = get_analytics_overview(days, athlete, db)
    return overview["running"]

@router.get("/readiness")
def get_analytics_readiness(
    days: int = Query(7, ge=7, le=90),
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    overview = get_analytics_overview(days, athlete, db)
    return overview["readiness"]

@router.get("/recovery")
def get_analytics_recovery(
    days: int = Query(7, ge=7, le=90),
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    overview = get_analytics_overview(days, athlete, db)
    return overview["recovery"]

@router.get("/hydration")
def get_analytics_hydration(
    days: int = Query(7, ge=7, le=90),
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    start_date = date.today() - timedelta(days=days - 1)
    rows = db.execute(
        select(Hydration.date, func.sum(Hydration.amount_ml))
        .where(Hydration.athlete_id == athlete.id, Hydration.date >= start_date)
        .group_by(Hydration.date)
        .order_by(Hydration.date.asc())
    ).all()
    return [{"date": str(day), "consumed_ml": round(float(amount or 0))} for day, amount in rows]

@router.get("/nutrition")
def get_analytics_nutrition(
    days: int = Query(7, ge=7, le=90),
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    start_date = date.today() - timedelta(days=days - 1)
    logs = db.scalars(
        select(MealLog)
        .where(MealLog.athlete_id == athlete.id, MealLog.date >= start_date)
        .order_by(MealLog.date.asc())
    ).all()

    # Aggregate daily calories and protein
    daily_map = {}
    for log in logs:
        d_str = str(log.date)
        if d_str not in daily_map:
            daily_map[d_str] = {"date": d_str, "calories": 0.0, "protein_g": 0.0, "carbs_g": 0.0}
        for item in log.items:
            m = float(item.quantity) * float(item.serving_multiplier)
            daily_map[d_str]["calories"] += float(item.food.calories) * m
            daily_map[d_str]["protein_g"] += float(item.food.protein_g) * m
            daily_map[d_str]["carbs_g"] += float(item.food.carbohydrates_g) * m

    result = list(daily_map.values())
    for r in result:
        r["calories"] = round(r["calories"])
        r["protein_g"] = round(r["protein_g"], 1)
        r["carbs_g"] = round(r["carbs_g"], 1)

    return {
        "period_days": days,
        "history": result,
    }
