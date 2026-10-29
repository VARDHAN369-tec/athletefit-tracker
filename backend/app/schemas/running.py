import datetime
from pydantic import BaseModel, Field

class ActivityIn(BaseModel):
    date: datetime.date = Field(default_factory=datetime.date.today)
    start_time: str | None = None
    duration_minutes: float = Field(gt=0.0, le=1440.0, description="Duration in minutes")
    distance_km: float | None = Field(default=None, ge=0.0, le=500.0, description="Distance in kilometers")
    rpe: int = Field(ge=1, le=10, description="Rate of Perceived Exertion (1-10)")
    calories_burned: float | None = Field(default=None, ge=0.0)
    elevation_gain: float | None = Field(default=None, ge=0.0)
    workout_type: str = Field(min_length=2, max_length=50)
    notes: str | None = None

class ActivityOut(ActivityIn):
    id: int
    athlete_id: int
    average_pace: float | None = None
    average_speed: float | None = None
    training_load: float | None = None
