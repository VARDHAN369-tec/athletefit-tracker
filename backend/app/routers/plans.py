from __future__ import annotations
from datetime import date
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from ..database import get_db
from ..deps import current_athlete
from ..models.athlete import Athlete
from ..services.daily_schedule_service import (
    generate_daily_schedule,
    get_or_generate_plan,
    get_plan_nutrition_comparison,
    get_plan_progress,
    update_event_details,
    complete_scheduled_event,
)

router = APIRouter(prefix="/api/plans", tags=["daily_plans"])

class GeneratePlanRequest(BaseModel):
    date: str | None = None
    force_replace: bool = False

class UpdateEventRequest(BaseModel):
    status: str | None = None
    start_time: str | None = None
    end_time: str | None = None
    actual_notes: str | None = None

class CompleteEventRequest(BaseModel):
    actual_duration: float | None = None
    actual_distance: float | None = None
    actual_rpe: int | None = None
    actual_calories: float | None = None
    actual_protein: float | None = None
    actual_carbohydrates: float | None = None
    actual_fat: float | None = None
    actual_fiber: float | None = None
    actual_amount_ml: float | None = None
    notes: str | None = None

def parse_date(date_str: str | None) -> date:
    if not date_str or date_str.lower() == "today":
        return date.today()
    try:
        return date.fromisoformat(date_str)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format. Expected YYYY-MM-DD")

@router.post("/generate")
def api_generate_plan(
    payload: GeneratePlanRequest | None = None,
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    """Generate a personalized daily schedule using athlete inputs and predefined MySQL data."""
    plan_date = parse_date(payload.date if payload else None)
    force_replace = payload.force_replace if payload else False
    try:
        return generate_daily_schedule(
            db, athlete.id, plan_date, preserve_completed=not force_replace
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/today")
def api_get_today_plan(
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    """Return today's complete daily schedule."""
    today_date = date.today()
    try:
        return get_or_generate_plan(db, athlete.id, today_date)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{plan_date_str}")
def api_get_plan_by_date(
    plan_date_str: str,
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    """Return the daily schedule for a specific date (YYYY-MM-DD)."""
    p_date = parse_date(plan_date_str)
    try:
        return get_or_generate_plan(db, athlete.id, p_date)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{plan_date_str}/nutrition")
def api_get_plan_nutrition(
    plan_date_str: str,
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    """Return planned vs actual nutrition comparison for the specified date."""
    p_date = parse_date(plan_date_str)
    try:
        return get_plan_nutrition_comparison(db, athlete.id, p_date)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/{plan_date_str}/progress")
def api_get_plan_progress(
    plan_date_str: str,
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    """Return breakdown of completed, pending, skipped, and rescheduled events."""
    p_date = parse_date(plan_date_str)
    try:
        return get_plan_progress(db, athlete.id, p_date)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@router.patch("/events/{event_id}")
def api_update_event(
    event_id: int,
    payload: UpdateEventRequest,
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    """Update event status or permitted scheduling details."""
    try:
        return update_event_details(db, athlete.id, event_id, payload.model_dump(exclude_unset=True))
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/events/{event_id}/complete")
def api_complete_event(
    event_id: int,
    payload: CompleteEventRequest,
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    """Mark an event complete and record actual intake or performance metrics in MySQL."""
    try:
        return complete_scheduled_event(db, athlete.id, event_id, payload.model_dump(exclude_unset=True))
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/regenerate")
def api_regenerate_plan(
    payload: GeneratePlanRequest | None = None,
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    """
    Regenerate remaining daily schedule after input changes,
    strictly preserving completed events and actual historical logs.
    """
    plan_date = parse_date(payload.date if payload else None)
    try:
        return generate_daily_schedule(
            db, athlete.id, plan_date, preserve_completed=True
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
