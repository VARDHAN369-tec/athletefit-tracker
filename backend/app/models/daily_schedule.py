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
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from ..database import Base

class DailyPlan(Base):
    __tablename__ = "daily_plans"
    __table_args__ = (
        UniqueConstraint("athlete_id", "plan_date", name="uq_daily_plan_athlete_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    athlete_id: Mapped[int] = mapped_column(ForeignKey("athletes.id", ondelete="CASCADE"), index=True)
    plan_date: Mapped[date] = mapped_column(Date, index=True)

    readiness_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    recovery_score: Mapped[int | None] = mapped_column(Integer, nullable=True)

    bmr: Mapped[float | None] = mapped_column(Float, nullable=True)
    tdee: Mapped[float | None] = mapped_column(Float, nullable=True)

    calorie_target: Mapped[float] = mapped_column(Float, default=2500.0)
    protein_target: Mapped[float] = mapped_column(Float, default=120.0)
    carbohydrate_target: Mapped[float] = mapped_column(Float, default=350.0)
    fat_target: Mapped[float] = mapped_column(Float, default=70.0)
    fiber_target: Mapped[float] = mapped_column(Float, default=30.0)
    hydration_target: Mapped[float] = mapped_column(Float, default=2500.0)

    # status: "provisional", "generated", "in_progress", "completed"
    status: Mapped[str] = mapped_column(String(40), default="generated")
    warnings: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)

    generated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    athlete: Mapped["Athlete"] = relationship("Athlete", back_populates="daily_plans")
    events: Mapped[list["ScheduledEvent"]] = relationship(
        "ScheduledEvent",
        back_populates="daily_plan",
        cascade="all, delete-orphan",
        order_by="ScheduledEvent.start_time",
    )


class ScheduledEvent(Base):
    __tablename__ = "scheduled_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    daily_plan_id: Mapped[int] = mapped_column(ForeignKey("daily_plans.id", ondelete="CASCADE"), index=True)

    # "workout", "meal", "hydration", "recovery"
    event_type: Mapped[str] = mapped_column(String(40), index=True)
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    start_time: Mapped[str] = mapped_column(String(10))  # e.g. "07:00"
    end_time: Mapped[str] = mapped_column(String(10))    # e.g. "07:45"

    # "pending", "completed", "skipped", "rescheduled"
    status: Mapped[str] = mapped_column(String(30), default="pending", index=True)
    priority: Mapped[str] = mapped_column(String(20), default="medium")

    reason: Mapped[str] = mapped_column(Text)
    source_metrics: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    actual_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    daily_plan: Mapped[DailyPlan] = relationship("DailyPlan", back_populates="events")

    # One-to-one specialized detail records
    meal: Mapped["ScheduledMeal | None"] = relationship(
        "ScheduledMeal", back_populates="event", uselist=False, cascade="all, delete-orphan"
    )
    workout: Mapped["ScheduledWorkout | None"] = relationship(
        "ScheduledWorkout", back_populates="event", uselist=False, cascade="all, delete-orphan"
    )
    hydration: Mapped["ScheduledHydration | None"] = relationship(
        "ScheduledHydration", back_populates="event", uselist=False, cascade="all, delete-orphan"
    )


class ScheduledMeal(Base):
    __tablename__ = "scheduled_meals"

    id: Mapped[int] = mapped_column(primary_key=True)
    scheduled_event_id: Mapped[int] = mapped_column(
        ForeignKey("scheduled_events.id", ondelete="CASCADE"), unique=True
    )

    meal_type: Mapped[str] = mapped_column(String(60))  # Breakfast, Pre-run snack, Post-run recovery, Lunch, etc.

    planned_calories: Mapped[float] = mapped_column(Float, default=0.0)
    planned_protein: Mapped[float] = mapped_column(Float, default=0.0)
    planned_carbohydrates: Mapped[float] = mapped_column(Float, default=0.0)
    planned_fat: Mapped[float] = mapped_column(Float, default=0.0)
    planned_fiber: Mapped[float] = mapped_column(Float, default=0.0)

    actual_calories: Mapped[float | None] = mapped_column(Float, nullable=True)
    actual_protein: Mapped[float | None] = mapped_column(Float, nullable=True)
    actual_carbohydrates: Mapped[float | None] = mapped_column(Float, nullable=True)
    actual_fat: Mapped[float | None] = mapped_column(Float, nullable=True)
    actual_fiber: Mapped[float | None] = mapped_column(Float, nullable=True)

    event: Mapped[ScheduledEvent] = relationship("ScheduledEvent", back_populates="meal")
    items: Mapped[list["ScheduledMealItem"]] = relationship(
        "ScheduledMealItem", back_populates="scheduled_meal", cascade="all, delete-orphan"
    )


class ScheduledMealItem(Base):
    __tablename__ = "scheduled_meal_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    scheduled_meal_id: Mapped[int] = mapped_column(
        ForeignKey("scheduled_meals.id", ondelete="CASCADE"), index=True
    )
    food_id: Mapped[int] = mapped_column(ForeignKey("foods.id", ondelete="RESTRICT"))

    planned_quantity: Mapped[float] = mapped_column(Float, default=1.0)
    serving_unit: Mapped[str] = mapped_column(String(40))
    planned_nutrients: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    actual_quantity: Mapped[float | None] = mapped_column(Float, nullable=True)

    scheduled_meal: Mapped[ScheduledMeal] = relationship("ScheduledMeal", back_populates="items")
    food: Mapped["Food"] = relationship("Food")


class ScheduledWorkout(Base):
    __tablename__ = "scheduled_workouts"

    id: Mapped[int] = mapped_column(primary_key=True)
    scheduled_event_id: Mapped[int] = mapped_column(
        ForeignKey("scheduled_events.id", ondelete="CASCADE"), unique=True
    )
    workout_template_id: Mapped[int | None] = mapped_column(
        ForeignKey("running_workout_plans.id", ondelete="SET NULL"), nullable=True
    )

    workout_type: Mapped[str] = mapped_column(String(50))
    planned_duration: Mapped[int] = mapped_column(Integer)
    planned_distance: Mapped[float | None] = mapped_column(Float, nullable=True)
    target_rpe: Mapped[str] = mapped_column(String(20))

    warmup: Mapped[str] = mapped_column(Text)
    main_workout: Mapped[str] = mapped_column(Text)
    cooldown: Mapped[str] = mapped_column(Text)
    workout_objective: Mapped[str | None] = mapped_column(Text, nullable=True)

    actual_duration: Mapped[float | None] = mapped_column(Float, nullable=True)
    actual_distance: Mapped[float | None] = mapped_column(Float, nullable=True)
    actual_rpe: Mapped[int | None] = mapped_column(Integer, nullable=True)

    event: Mapped[ScheduledEvent] = relationship("ScheduledEvent", back_populates="workout")
    template: Mapped["WorkoutPlan | None"] = relationship("WorkoutPlan")


class ScheduledHydration(Base):
    __tablename__ = "scheduled_hydration"

    id: Mapped[int] = mapped_column(primary_key=True)
    scheduled_event_id: Mapped[int] = mapped_column(
        ForeignKey("scheduled_events.id", ondelete="CASCADE"), unique=True
    )

    planned_amount_ml: Mapped[float] = mapped_column(Float, default=300.0)
    actual_amount_ml: Mapped[float | None] = mapped_column(Float, default=0.0)

    event: Mapped[ScheduledEvent] = relationship("ScheduledEvent", back_populates="hydration")
