from __future__ import annotations
from datetime import datetime, date
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..database import get_db
from ..deps import current_athlete
from ..models.athlete import Athlete
from ..models.health import AthleteHealth, AthleteConsent
from ..schemas.health import (
    HealthSetupIn,
    HealthProfileOut,
    BasicInfoUpdate,
    BodyCompositionUpdate,
    MedicalHealthUpdate,
    SleepRecoveryBaselineUpdate,
    FitnessGoalsUpdate,
    DietaryPreferencesUpdate,
    ConsentRecordOut,
)

router = APIRouter(prefix="/api/health", tags=["health"])

def calculate_bmi_info(weight_kg: float | None, height_cm: float | None) -> tuple[float | None, str | None]:
    if not weight_kg or not height_cm or height_cm <= 0:
        return None, None
    height_m = height_cm / 100.0
    bmi = round(weight_kg / (height_m * height_m), 1)
    if bmi < 18.5:
        category = "Underweight"
    elif bmi < 25.0:
        category = "Normal weight"
    elif bmi < 30.0:
        category = "Overweight"
    else:
        category = "Obesity"
    return bmi, category

def estimate_bmr(weight_kg: float, height_cm: float | None, age: int | None, gender: str | None) -> float | None:
    if not weight_kg:
        return None
    w = float(weight_kg)
    h = float(height_cm) if height_cm else 175.0
    a = float(age) if age else 25.0
    is_female = bool(gender and gender.lower().startswith("f"))
    if is_female:
        return round(10.0 * w + 6.25 * h - 5.0 * a - 161.0, 1)
    return round(10.0 * w + 6.25 * h - 5.0 * a + 5.0, 1)

def get_or_create_health(athlete: Athlete, db: Session) -> AthleteHealth:
    health = db.scalar(select(AthleteHealth).where(AthleteHealth.athlete_id == athlete.id))
    if not health:
        health = AthleteHealth(athlete_id=athlete.id, is_profile_completed=False)
        db.add(health)
        db.commit()
        db.refresh(health)
    return health

def format_health_profile_out(athlete: Athlete, health: AthleteHealth) -> HealthProfileOut:
    bmi, bmi_cat = calculate_bmi_info(athlete.weight_kg, athlete.height_cm)
    bmr = estimate_bmr(athlete.weight_kg, athlete.height_cm, athlete.age, athlete.gender)

    consents_out = [
        ConsentRecordOut(
            id=c.id,
            consent_purpose=c.consent_purpose,
            status=c.status,
            consented_at=c.consented_at,
            withdrawn_at=c.withdrawn_at,
        )
        for c in (athlete.consents or [])
    ]

    return HealthProfileOut(
        athlete_id=athlete.id,
        is_profile_completed=health.is_profile_completed,
        name=athlete.name,
        email=athlete.user.email if athlete.user else "",
        date_of_birth=health.date_of_birth,
        age=athlete.age,
        gender=athlete.gender,
        height_cm=athlete.height_cm,
        weight_kg=athlete.weight_kg,
        sport=athlete.sport or "Running",
        playing_position=health.playing_position,
        running_event=athlete.running_event,
        training_experience=athlete.training_experience,
        training_level=health.training_level,

        body_fat_percentage=health.body_fat_percentage,
        lean_body_mass_kg=health.lean_body_mass_kg,
        waist_circumference_cm=health.waist_circumference_cm,
        other_measurements=health.other_measurements,
        calculated_bmi=bmi,
        calculated_bmi_category=bmi_cat,
        calculated_bmr_estimate=bmr,

        existing_injuries=health.existing_injuries,
        injury_affected_area=health.injury_affected_area,
        injury_status=health.injury_status,
        injury_date=health.injury_date,
        exercise_restrictions=health.exercise_restrictions,
        has_activity_restrictions=health.has_activity_restrictions,
        current_pain_limitations=health.current_pain_limitations,
        medical_conditions=health.medical_conditions,
        medications=health.medications,
        emergency_contact=health.emergency_contact,

        baseline_sleep_hours=health.baseline_sleep_hours,
        baseline_sleep_quality=health.baseline_sleep_quality,
        baseline_recovery_level=health.baseline_recovery_level,
        baseline_fatigue_level=health.baseline_fatigue_level,
        baseline_muscle_soreness=health.baseline_muscle_soreness,
        baseline_stress_level=health.baseline_stress_level,

        fitness_goals=health.fitness_goals or [],
        fitness_goal_details=health.fitness_goal_details,

        dietary_preference=athlete.dietary_preference,
        food_allergies=health.food_allergies or athlete.allergies,
        food_intolerances=health.food_intolerances,
        dietary_restrictions=health.dietary_restrictions,
        avoid_foods=health.avoid_foods,

        consents=consents_out,
        updated_at=health.updated_at,
    )

@router.get("/profile", response_model=HealthProfileOut)
def get_health_profile(
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    health = get_or_create_health(athlete, db)
    return format_health_profile_out(athlete, health)

@router.post("/setup", response_model=HealthProfileOut)
def save_health_setup(
    body: HealthSetupIn,
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    """Complete full multi-section Health Information Setup."""
    health = get_or_create_health(athlete, db)

    # 1. Update Athlete base table
    if body.name:
        athlete.name = body.name.strip()
    if body.age is not None:
        athlete.age = body.age
    if body.gender is not None:
        athlete.gender = body.gender
    if body.height_cm is not None:
        athlete.height_cm = body.height_cm
    if body.weight_kg is not None:
        athlete.weight_kg = body.weight_kg
    if body.running_event is not None:
        athlete.running_event = body.running_event
    if body.training_experience is not None:
        athlete.training_experience = body.training_experience
    if body.dietary_preference is not None:
        athlete.dietary_preference = body.dietary_preference
    if body.food_allergies is not None:
        athlete.allergies = body.food_allergies

    # 2. Update AthleteHealth detailed table
    health.date_of_birth = body.date_of_birth
    health.playing_position = body.playing_position
    health.training_level = body.training_level

    # Body composition
    health.body_fat_percentage = body.body_fat_percentage
    health.lean_body_mass_kg = body.lean_body_mass_kg
    health.waist_circumference_cm = body.waist_circumference_cm
    health.other_measurements = body.other_measurements

    # Medical & Injuries
    health.existing_injuries = body.existing_injuries
    health.injury_affected_area = body.injury_affected_area
    health.injury_status = body.injury_status
    health.injury_date = body.injury_date
    health.exercise_restrictions = body.exercise_restrictions
    health.has_activity_restrictions = body.has_activity_restrictions or bool(body.exercise_restrictions)
    health.current_pain_limitations = body.current_pain_limitations
    health.medical_conditions = body.medical_conditions
    health.medications = body.medications
    health.emergency_contact = body.emergency_contact

    # Sleep baseline
    health.baseline_sleep_hours = body.baseline_sleep_hours
    health.baseline_sleep_quality = body.baseline_sleep_quality
    health.baseline_recovery_level = body.baseline_recovery_level
    health.baseline_fatigue_level = body.baseline_fatigue_level
    health.baseline_muscle_soreness = body.baseline_muscle_soreness
    health.baseline_stress_level = body.baseline_stress_level

    # Goals
    health.fitness_goals = body.fitness_goals
    health.fitness_goal_details = body.fitness_goal_details
    if body.fitness_goals:
        # Map primary goal to running_goal if applicable
        if "improve_endurance" in body.fitness_goals:
            athlete.running_goal = "endurance"
        elif "improve_speed" in body.fitness_goals:
            athlete.running_goal = "speed"
        elif "increase_strength" in body.fitness_goals:
            athlete.running_goal = "strength"
        elif "improve_recovery" in body.fitness_goals:
            athlete.running_goal = "recovery"

    # Dietary & Allergies
    health.food_allergies = body.food_allergies
    health.food_intolerances = body.food_intolerances
    health.dietary_restrictions = body.dietary_restrictions
    health.avoid_foods = body.avoid_foods

    health.is_profile_completed = True
    health.updated_at = datetime.utcnow()

    # 3. Record Consents
    if body.consent_health_data:
        c1 = AthleteConsent(
            athlete_id=athlete.id,
            consent_purpose="health_data_processing",
            status="granted",
            consented_at=datetime.utcnow(),
        )
        db.add(c1)

    if body.consent_fitness_tracking:
        c2 = AthleteConsent(
            athlete_id=athlete.id,
            consent_purpose="fitness_tracking",
            status="granted",
            consented_at=datetime.utcnow(),
        )
        db.add(c2)

    db.commit()
    db.refresh(athlete)
    db.refresh(health)
    return format_health_profile_out(athlete, health)


# Section-specific update endpoints for Section-by-Section editing
@router.put("/sections/basic", response_model=HealthProfileOut)
def update_basic_info(
    body: BasicInfoUpdate,
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    health = get_or_create_health(athlete, db)
    if body.name:
        athlete.name = body.name.strip()
    if body.date_of_birth is not None:
        health.date_of_birth = body.date_of_birth
    if body.age is not None:
        athlete.age = body.age
    if body.gender is not None:
        athlete.gender = body.gender
    if body.height_cm is not None:
        athlete.height_cm = body.height_cm
    if body.weight_kg is not None:
        athlete.weight_kg = body.weight_kg
    if body.playing_position is not None:
        health.playing_position = body.playing_position
    if body.running_event is not None:
        athlete.running_event = body.running_event
    if body.training_experience is not None:
        athlete.training_experience = body.training_experience
    if body.training_level is not None:
        health.training_level = body.training_level

    health.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(athlete)
    db.refresh(health)
    return format_health_profile_out(athlete, health)


@router.put("/sections/body-composition", response_model=HealthProfileOut)
def update_body_composition(
    body: BodyCompositionUpdate,
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    health = get_or_create_health(athlete, db)
    health.body_fat_percentage = body.body_fat_percentage
    health.lean_body_mass_kg = body.lean_body_mass_kg
    health.waist_circumference_cm = body.waist_circumference_cm
    health.other_measurements = body.other_measurements

    health.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(athlete)
    db.refresh(health)
    return format_health_profile_out(athlete, health)


@router.put("/sections/medical", response_model=HealthProfileOut)
def update_medical_info(
    body: MedicalHealthUpdate,
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    health = get_or_create_health(athlete, db)
    health.existing_injuries = body.existing_injuries
    health.injury_affected_area = body.injury_affected_area
    health.injury_status = body.injury_status
    health.injury_date = body.injury_date
    health.exercise_restrictions = body.exercise_restrictions
    health.has_activity_restrictions = body.has_activity_restrictions or bool(body.exercise_restrictions)
    health.current_pain_limitations = body.current_pain_limitations
    health.medical_conditions = body.medical_conditions
    health.medications = body.medications
    health.emergency_contact = body.emergency_contact

    health.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(athlete)
    db.refresh(health)
    return format_health_profile_out(athlete, health)


@router.put("/sections/sleep-baseline", response_model=HealthProfileOut)
def update_sleep_baseline(
    body: SleepRecoveryBaselineUpdate,
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    health = get_or_create_health(athlete, db)
    health.baseline_sleep_hours = body.baseline_sleep_hours
    health.baseline_sleep_quality = body.baseline_sleep_quality
    health.baseline_recovery_level = body.baseline_recovery_level
    health.baseline_fatigue_level = body.baseline_fatigue_level
    health.baseline_muscle_soreness = body.baseline_muscle_soreness
    health.baseline_stress_level = body.baseline_stress_level

    health.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(athlete)
    db.refresh(health)
    return format_health_profile_out(athlete, health)


@router.put("/sections/goals", response_model=HealthProfileOut)
def update_fitness_goals(
    body: FitnessGoalsUpdate,
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    health = get_or_create_health(athlete, db)
    health.fitness_goals = body.fitness_goals
    health.fitness_goal_details = body.fitness_goal_details
    if body.fitness_goals:
        if "improve_endurance" in body.fitness_goals:
            athlete.running_goal = "endurance"
        elif "improve_speed" in body.fitness_goals:
            athlete.running_goal = "speed"
        elif "increase_strength" in body.fitness_goals:
            athlete.running_goal = "strength"
        elif "improve_recovery" in body.fitness_goals:
            athlete.running_goal = "recovery"

    health.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(athlete)
    db.refresh(health)
    return format_health_profile_out(athlete, health)


@router.put("/sections/dietary", response_model=HealthProfileOut)
def update_dietary_preferences(
    body: DietaryPreferencesUpdate,
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    health = get_or_create_health(athlete, db)
    if body.dietary_preference is not None:
        athlete.dietary_preference = body.dietary_preference
    if body.food_allergies is not None:
        athlete.allergies = body.food_allergies
        health.food_allergies = body.food_allergies
    health.food_intolerances = body.food_intolerances
    health.dietary_restrictions = body.dietary_restrictions
    health.avoid_foods = body.avoid_foods

    health.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(athlete)
    db.refresh(health)
    return format_health_profile_out(athlete, health)


@router.post("/consent/withdraw", response_model=HealthProfileOut)
def withdraw_health_consent(
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    """Allow athlete to withdraw optional health data processing consent."""
    consents = db.scalars(
        select(AthleteConsent).where(
            AthleteConsent.athlete_id == athlete.id,
            AthleteConsent.consent_purpose == "health_data_processing",
            AthleteConsent.status == "granted",
        )
    ).all()
    for c in consents:
        c.status = "withdrawn"
        c.withdrawn_at = datetime.utcnow()

    db.commit()
    health = get_or_create_health(athlete, db)
    return format_health_profile_out(athlete, health)
