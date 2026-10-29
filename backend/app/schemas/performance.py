import datetime
from pydantic import BaseModel, Field

class PerformanceIn(BaseModel):
    date: datetime.date = Field(default_factory=datetime.date.today)
    metric: str = Field(min_length=1, max_length=60)
    value: float
    unit: str = Field(min_length=1, max_length=30)
    notes: str | None = None

class PerformanceOut(PerformanceIn):
    id: int
    athlete_id: int
