from pydantic import BaseModel

class WorkoutPlanOut(BaseModel):
    id: int
    name: str
    workout_type: str
    goal: str
    difficulty: str
    duration_minutes: int
    distance_km: float | None = None
    warmup: str
    main_workout: str
    cooldown: str
    target_rpe: str
    description: str
