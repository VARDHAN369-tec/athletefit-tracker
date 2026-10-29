from pydantic import BaseModel, Field

class AthleteUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    age: int | None = Field(default=None, ge=12, le=100)
    gender: str | None = None
    height_cm: float | None = Field(default=None, ge=100.0, le=250.0)
    weight_kg: float | None = Field(default=None, gt=25.0, le=250.0)
    running_event: str | None = None
    running_goal: str | None = None
    dietary_preference: str | None = None
    allergies: str | None = None

class AthleteOut(BaseModel):
    id: int
    name: str
    age: int | None = None
    gender: str | None = None
    height_cm: float | None = None
    weight_kg: float
    sport: str = "Running"
    running_event: str | None = None
    running_goal: str
    dietary_preference: str | None = None
    allergies: str | None = None
