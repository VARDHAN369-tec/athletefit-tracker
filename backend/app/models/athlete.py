from datetime import datetime
from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from ..database import Base

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    token: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    athlete: Mapped["Athlete"] = relationship(back_populates="user", uselist=False, cascade="all, delete-orphan")

class Athlete(Base):
    __tablename__ = "athletes"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    gender: Mapped[str | None] = mapped_column(String(30), nullable=True)
    height_cm: Mapped[float | None] = mapped_column(Float, nullable=True)
    weight_kg: Mapped[float] = mapped_column(Float, default=70.0)
    sport: Mapped[str] = mapped_column(String(30), default="Running")
    running_event: Mapped[str | None] = mapped_column(String(60), nullable=True)
    running_goal: Mapped[str] = mapped_column(String(60), default="endurance")
    dietary_preference: Mapped[str | None] = mapped_column(String(60), nullable=True)
    allergies: Mapped[str | None] = mapped_column(Text, nullable=True)
    training_experience: Mapped[str | None] = mapped_column(String(40), default="intermediate", nullable=True)
    body_composition_goal: Mapped[str | None] = mapped_column(String(40), default="maintenance", nullable=True)
    preferred_wake_up_time: Mapped[str | None] = mapped_column(String(10), default="06:30", nullable=True)
    preferred_sleep_time: Mapped[str | None] = mapped_column(String(10), default="22:30", nullable=True)
    preferred_workout_time: Mapped[str | None] = mapped_column(String(10), default="07:30", nullable=True)
    available_meal_times: Mapped[str | None] = mapped_column(Text, nullable=True)
    daily_schedule_constraints: Mapped[str | None] = mapped_column(Text, nullable=True)

    user: Mapped[User] = relationship(back_populates="athlete")
    checkins: Mapped[list["DailyCheckin"]] = relationship("DailyCheckin", back_populates="athlete", cascade="all, delete-orphan")
    running_activities: Mapped[list["RunningActivity"]] = relationship("RunningActivity", back_populates="athlete", cascade="all, delete-orphan")
    hydration_entries: Mapped[list["Hydration"]] = relationship("Hydration", back_populates="athlete", cascade="all, delete-orphan")
    meal_logs: Mapped[list["MealLog"]] = relationship("MealLog", back_populates="athlete", cascade="all, delete-orphan")
    performance_records: Mapped[list["Performance"]] = relationship("Performance", back_populates="athlete", cascade="all, delete-orphan")
    daily_metrics: Mapped[list["DailyMetric"]] = relationship("DailyMetric", back_populates="athlete", cascade="all, delete-orphan")
    recommendations: Mapped[list["Recommendation"]] = relationship("Recommendation", back_populates="athlete", cascade="all, delete-orphan")
    daily_plans: Mapped[list["DailyPlan"]] = relationship("DailyPlan", back_populates="athlete", cascade="all, delete-orphan")
    health_profile: Mapped["AthleteHealth"] = relationship("AthleteHealth", back_populates="athlete", uselist=False, cascade="all, delete-orphan")
    consents: Mapped[list["AthleteConsent"]] = relationship("AthleteConsent", back_populates="athlete", cascade="all, delete-orphan")
