from __future__ import annotations
from datetime import date, datetime
from pydantic import BaseModel, Field

# Section A: Basic
class BasicInfoUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    date_of_birth: date | None = None
    age: int | None = Field(default=None, ge=10, le=110)
    gender: str | None = None
    height_cm: float | None = Field(default=None, ge=50.0, le=260.0)
    weight_kg: float | None = Field(default=None, ge=20.0, le=300.0)
    sport: str | None = "Running"
    playing_position: str | None = None
    running_event: str | None = None
    training_experience: str | None = None
    training_level: str | None = None

# Section B: Body Composition
class BodyCompositionUpdate(BaseModel):
    body_fat_percentage: float | None = Field(default=None, ge=3.0, le=60.0)
    lean_body_mass_kg: float | None = Field(default=None, ge=15.0, le=200.0)
    waist_circumference_cm: float | None = Field(default=None, ge=30.0, le=250.0)
    other_measurements: str | None = None

# Section C: Medical & Health
class MedicalHealthUpdate(BaseModel):
    existing_injuries: str | None = None
    injury_affected_area: str | None = None
    injury_status: str | None = None
    injury_date: date | None = None
    exercise_restrictions: str | None = None
    has_activity_restrictions: bool = False
    current_pain_limitations: str | None = None
    medical_conditions: str | None = None
    medications: str | None = None
    emergency_contact: str | None = None

# Section D: Baseline Sleep & Recovery
class SleepRecoveryBaselineUpdate(BaseModel):
    baseline_sleep_hours: float | None = Field(default=None, ge=2.0, le=16.0)
    baseline_sleep_quality: int | None = Field(default=None, ge=1, le=10)
    baseline_recovery_level: int | None = Field(default=None, ge=1, le=4)
    baseline_fatigue_level: int | None = Field(default=None, ge=1, le=10)
    baseline_muscle_soreness: int | None = Field(default=None, ge=1, le=10)
    baseline_stress_level: int | None = Field(default=None, ge=1, le=10)

# Section E: Fitness Goals
class FitnessGoalsUpdate(BaseModel):
    fitness_goals: list[str] = Field(default_factory=list)
    fitness_goal_details: str | None = None

# Section F: Dietary Preferences & Allergies
class DietaryPreferencesUpdate(BaseModel):
    dietary_preference: str | None = None
    food_allergies: str | None = None
    food_intolerances: str | None = None
    dietary_restrictions: str | None = None
    avoid_foods: str | None = None

# Full Setup / Onboarding Schema
class HealthSetupIn(BaseModel):
    # Basic
    name: str | None = None
    date_of_birth: date | None = None
    age: int | None = Field(default=None, ge=10, le=110)
    gender: str | None = None
    height_cm: float | None = Field(default=None, ge=50.0, le=260.0)
    weight_kg: float = Field(default=70.0, ge=20.0, le=300.0)
    sport: str = "Running"
    playing_position: str | None = None
    running_event: str | None = None
    training_experience: str | None = None
    training_level: str | None = None

    # Body Composition (optional)
    body_fat_percentage: float | None = Field(default=None, ge=3.0, le=60.0)
    lean_body_mass_kg: float | None = Field(default=None, ge=15.0, le=200.0)
    waist_circumference_cm: float | None = Field(default=None, ge=30.0, le=250.0)
    other_measurements: str | None = None

    # Medical & Health (optional)
    existing_injuries: str | None = None
    injury_affected_area: str | None = None
    injury_status: str | None = None
    injury_date: date | None = None
    exercise_restrictions: str | None = None
    has_activity_restrictions: bool = False
    current_pain_limitations: str | None = None
    medical_conditions: str | None = None
    medications: str | None = None
    emergency_contact: str | None = None

    # Baseline Sleep & Recovery
    baseline_sleep_hours: float | None = Field(default=None, ge=2.0, le=16.0)
    baseline_sleep_quality: int | None = Field(default=None, ge=1, le=10)
    baseline_recovery_level: int | None = Field(default=None, ge=1, le=4)
    baseline_fatigue_level: int | None = Field(default=None, ge=1, le=10)
    baseline_muscle_soreness: int | None = Field(default=None, ge=1, le=10)
    baseline_stress_level: int | None = Field(default=None, ge=1, le=10)

    # Fitness Goals
    fitness_goals: list[str] = Field(default_factory=list)
    fitness_goal_details: str | None = None

    # Dietary & Allergies
    dietary_preference: str | None = None
    food_allergies: str | None = None
    food_intolerances: str | None = None
    dietary_restrictions: str | None = None
    avoid_foods: str | None = None

    # Consent
    consent_health_data: bool = True
    consent_fitness_tracking: bool = True


class ConsentRecordOut(BaseModel):
    id: int
    consent_purpose: str
    status: str
    consented_at: datetime
    withdrawn_at: datetime | None = None


class HealthProfileOut(BaseModel):
    athlete_id: int
    is_profile_completed: bool

    # Basic
    name: str
    email: str
    date_of_birth: date | None = None
    age: int | None = None
    gender: str | None = None
    height_cm: float | None = None
    weight_kg: float
    sport: str = "Running"
    playing_position: str | None = None
    running_event: str | None = None
    training_experience: str | None = None
    training_level: str | None = None

    # Body Composition & Estimates
    body_fat_percentage: float | None = None
    lean_body_mass_kg: float | None = None
    waist_circumference_cm: float | None = None
    other_measurements: str | None = None
    calculated_bmi: float | None = None
    calculated_bmi_category: str | None = None
    calculated_bmr_estimate: float | None = None

    # Medical & Health
    existing_injuries: str | None = None
    injury_affected_area: str | None = None
    injury_status: str | None = None
    injury_date: date | None = None
    exercise_restrictions: str | None = None
    has_activity_restrictions: bool = False
    current_pain_limitations: str | None = None
    medical_conditions: str | None = None
    medications: str | None = None
    emergency_contact: str | None = None

    # Baseline Sleep & Recovery
    baseline_sleep_hours: float | None = None
    baseline_sleep_quality: int | None = None
    baseline_recovery_level: int | None = None
    baseline_fatigue_level: int | None = None
    baseline_muscle_soreness: int | None = None
    baseline_stress_level: int | None = None

    # Fitness Goals
    fitness_goals: list[str] = Field(default_factory=list)
    fitness_goal_details: str | None = None

    # Dietary & Allergies
    dietary_preference: str | None = None
    food_allergies: str | None = None
    food_intolerances: str | None = None
    dietary_restrictions: str | None = None
    avoid_foods: str | None = None

    # Consents
    consents: list[ConsentRecordOut] = Field(default_factory=list)
    updated_at: datetime | None = None
