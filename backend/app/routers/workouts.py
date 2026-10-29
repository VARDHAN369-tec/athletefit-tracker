from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..database import get_db
from ..models.workout_plan import WorkoutPlan
from ..schemas.workout_plan import WorkoutPlanOut

router = APIRouter(prefix="/api/workouts", tags=["workouts"])

@router.get("/plans", response_model=list[WorkoutPlanOut])
def list_workout_plans(db: Session = Depends(get_db)):
    plans = db.scalars(select(WorkoutPlan).order_by(WorkoutPlan.difficulty.asc(), WorkoutPlan.id.asc())).all()
    return plans

@router.get("/plans/{plan_id}", response_model=WorkoutPlanOut)
def get_workout_plan(plan_id: int, db: Session = Depends(get_db)):
    plan = db.get(WorkoutPlan, plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="Running workout plan not found.")
    return plan
