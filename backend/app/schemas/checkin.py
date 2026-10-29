import datetime
from pydantic import BaseModel, Field

class CheckinIn(BaseModel):
    mood: int = Field(ge=1, le=5, description="1=Low motivation to 5=Energetic")
    sleep_hours: float = Field(ge=0.0, le=16.0, description="Hours slept")
    sleep_quality: int = Field(ge=1, le=10, description="1=Poor to 10=Excellent")
    recovery: int = Field(ge=1, le=4, description="1=Poor to 4=Fully recovered")
    energy: int = Field(ge=1, le=10, description="1=Drained to 10=Peak")
    motivation: int = Field(default=5, ge=1, le=10)
    stress: int = Field(ge=1, le=10, description="1=Relaxed to 10=Severe stress")
    soreness: int = Field(ge=1, le=10, description="1=None to 10=Severe")
    fatigue: int = Field(default=0, ge=0, le=10)
    pain: int = Field(default=0, ge=0, le=2, description="0=None, 1=Minor, 2=Significant")
    injury: bool = Field(default=False)
    rest_requirement: int = Field(default=0, ge=0, le=3, description="0=No, 1=Slightly, 2=Moderate, 3=Definitely")

class CheckinOut(CheckinIn):
    id: int
    athlete_id: int
    date: datetime.date
    readiness_score: int | None = None
    recovery_score: int | None = None
