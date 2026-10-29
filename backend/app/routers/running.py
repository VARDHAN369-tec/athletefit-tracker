from datetime import date, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..database import get_db
from ..deps import current_athlete
from ..models.athlete import Athlete
from ..models.running import RunningActivity
from ..schemas.running import ActivityIn
from ..calculations.running import calculate_pace, calculate_speed, running_metrics

router = APIRouter(prefix="/api/running", tags=["running"])

def serialize_activity(a: RunningActivity) -> dict:
    dur = float(a.duration_minutes or 0)
    rpe = int(a.rpe or 0)
    return {
        "id": a.id,
        "athlete_id": a.athlete_id,
        "date": str(a.date),
        "start_time": a.start_time,
        "duration_minutes": a.duration_minutes,
        "distance_km": a.distance_km,
        "average_pace": a.average_pace,
        "average_speed": a.average_speed,
        "rpe": a.rpe,
        "calories_burned": a.calories_burned,
        "elevation_gain": a.elevation_gain,
        "workout_type": a.workout_type,
        "notes": a.notes,
        "training_load": round(dur * rpe, 1),
    }

@router.post("/activities")
def create_activity(
    body: ActivityIn,
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    dur = body.duration_minutes
    dist = body.distance_km
    pace = calculate_pace(dur, dist)
    spd = calculate_speed(dur, dist)

    activity = RunningActivity(
        athlete_id=athlete.id,
        date=body.date,
        start_time=body.start_time,
        duration_minutes=dur,
        distance_km=dist,
        average_pace=pace,
        average_speed=spd,
        rpe=body.rpe,
        calories_burned=body.calories_burned,
        elevation_gain=body.elevation_gain,
        workout_type=body.workout_type,
        notes=body.notes,
    )
    db.add(activity)
    db.commit()
    db.refresh(activity)

    return serialize_activity(activity)

@router.get("/activities")
def list_activities(
    days: int = Query(30, ge=1, le=90),
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    start_date = date.today() - timedelta(days=days - 1)
    activities = db.scalars(
        select(RunningActivity)
        .where(RunningActivity.athlete_id == athlete.id, RunningActivity.date >= start_date)
        .order_by(RunningActivity.date.desc(), RunningActivity.id.desc())
    ).all()
    return [serialize_activity(a) for a in activities]

@router.get("/activities/today")
def get_today_activities(
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    today_date = date.today()
    activities = db.scalars(
        select(RunningActivity)
        .where(RunningActivity.athlete_id == athlete.id, RunningActivity.date == today_date)
        .order_by(RunningActivity.id.desc())
    ).all()
    return {
        "activities": [serialize_activity(a) for a in activities],
        "metrics": running_metrics(activities),
    }

@router.get("/activities/{activity_id}")
def get_activity_detail(
    activity_id: int,
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    activity = db.get(RunningActivity, activity_id)
    if not activity or activity.athlete_id != athlete.id:
        raise HTTPException(status_code=404, detail="Running activity not found.")
    return serialize_activity(activity)

@router.put("/activities/{activity_id}")
def update_activity(
    activity_id: int,
    body: ActivityIn,
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    activity = db.get(RunningActivity, activity_id)
    if not activity or activity.athlete_id != athlete.id:
        raise HTTPException(status_code=404, detail="Running activity not found.")

    dur = body.duration_minutes
    dist = body.distance_km
    activity.date = body.date
    activity.start_time = body.start_time
    activity.duration_minutes = dur
    activity.distance_km = dist
    activity.average_pace = calculate_pace(dur, dist)
    activity.average_speed = calculate_speed(dur, dist)
    activity.rpe = body.rpe
    activity.calories_burned = body.calories_burned
    activity.elevation_gain = body.elevation_gain
    activity.workout_type = body.workout_type
    activity.notes = body.notes

    db.commit()
    db.refresh(activity)
    return serialize_activity(activity)

@router.delete("/activities/{activity_id}")
def delete_activity(
    activity_id: int,
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    activity = db.get(RunningActivity, activity_id)
    if not activity or activity.athlete_id != athlete.id:
        raise HTTPException(status_code=404, detail="Running activity not found.")
    db.delete(activity)
    db.commit()
    return {"deleted": activity_id, "status": "ok"}
