from sqlalchemy import Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from ..database import Base

class WorkoutPlan(Base):
    __tablename__ = "running_workout_plans"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    workout_type: Mapped[str] = mapped_column(String(50), unique=True)
    goal: Mapped[str] = mapped_column(String(60))
    difficulty: Mapped[str] = mapped_column(String(30))
    duration_minutes: Mapped[int] = mapped_column(Integer)
    distance_km: Mapped[float | None] = mapped_column(Float, nullable=True)
    warmup: Mapped[str] = mapped_column(Text)
    main_workout: Mapped[str] = mapped_column(Text)
    cooldown: Mapped[str] = mapped_column(Text)
    target_rpe: Mapped[str] = mapped_column(String(20))
    description: Mapped[str] = mapped_column(Text)
