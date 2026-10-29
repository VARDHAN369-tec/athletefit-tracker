from __future__ import annotations
from datetime import datetime, date
from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from ..database import Base

class AthleteHealth(Base):
    __tablename__ = "athlete_health"

    id: Mapped[int] = mapped_column(primary_key=True)
    athlete_id: Mapped[int] = mapped_column(ForeignKey("athletes.id", ondelete="CASCADE"), unique=True, index=True)

    # Section A: Basic Athlete Information (extra fields beyond athletes table)
    date_of_birth: Mapped[date | None] = mapped_column(Date, nullable=True)
    training_level: Mapped[str | None] = mapped_column(String(40), nullable=True)  # beginner, intermediate, advanced, elite
    playing_position: Mapped[str | None] = mapped_column(String(60), nullable=True)

    # Section B: Body Composition
    body_fat_percentage: Mapped[float | None] = mapped_column(Float, nullable=True)
    lean_body_mass_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    waist_circumference_cm: Mapped[float | None] = mapped_column(Float, nullable=True)
    other_measurements: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Section C: Medical and Health Information
    existing_injuries: Mapped[str | None] = mapped_column(Text, nullable=True)
    injury_affected_area: Mapped[str | None] = mapped_column(String(100), nullable=True)
    injury_status: Mapped[str | None] = mapped_column(String(50), nullable=True)  # active, recovering, resolved
    injury_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    exercise_restrictions: Mapped[str | None] = mapped_column(Text, nullable=True)
    has_activity_restrictions: Mapped[bool] = mapped_column(Boolean, default=False)
    current_pain_limitations: Mapped[str | None] = mapped_column(Text, nullable=True)
    medical_conditions: Mapped[str | None] = mapped_column(Text, nullable=True)
    medications: Mapped[str | None] = mapped_column(Text, nullable=True)
    emergency_contact: Mapped[str | None] = mapped_column(String(150), nullable=True)

    # Section D: Sleep and Recovery Baseline
    baseline_sleep_hours: Mapped[float | None] = mapped_column(Float, nullable=True)
    baseline_sleep_quality: Mapped[int | None] = mapped_column(Integer, nullable=True)  # 1-10
    baseline_recovery_level: Mapped[int | None] = mapped_column(Integer, nullable=True)  # 1-4
    baseline_fatigue_level: Mapped[int | None] = mapped_column(Integer, nullable=True)  # 1-10
    baseline_muscle_soreness: Mapped[int | None] = mapped_column(Integer, nullable=True)  # 1-10
    baseline_stress_level: Mapped[int | None] = mapped_column(Integer, nullable=True)  # 1-10

    # Section E: Fitness Goals (stored as JSON array or text)
    fitness_goals: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    fitness_goal_details: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Section F: Dietary Information & Allergies
    food_allergies: Mapped[str | None] = mapped_column(Text, nullable=True)
    food_intolerances: Mapped[str | None] = mapped_column(Text, nullable=True)
    dietary_restrictions: Mapped[str | None] = mapped_column(Text, nullable=True)
    avoid_foods: Mapped[str | None] = mapped_column(Text, nullable=True)

    is_profile_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    athlete: Mapped["Athlete"] = relationship("Athlete", back_populates="health_profile")


class AthleteConsent(Base):
    __tablename__ = "athlete_consents"

    id: Mapped[int] = mapped_column(primary_key=True)
    athlete_id: Mapped[int] = mapped_column(ForeignKey("athletes.id", ondelete="CASCADE"), index=True)
    consent_purpose: Mapped[str] = mapped_column(String(120))  # e.g. health_data_processing, fitness_tracking
    status: Mapped[str] = mapped_column(String(30), default="granted")  # granted, withdrawn
    consented_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    athlete: Mapped["Athlete"] = relationship("Athlete", back_populates="consents")
