from __future__ import annotations
from datetime import datetime, date, timedelta
from typing import Any
from sqlalchemy import select, delete
from sqlalchemy.orm import Session, selectinload

from ..models.athlete import Athlete
from ..models.checkin import DailyCheckin
from ..models.food import Food
from ..models.meal import MealTemplate, MealLog, MealLogItem
from ..models.workout_plan import WorkoutPlan
from ..models.running import RunningActivity
from ..models.hydration import Hydration
from ..models.daily_schedule import (
    DailyPlan,
    ScheduledEvent,
    ScheduledMeal,
    ScheduledMealItem,
    ScheduledWorkout,
    ScheduledHydration,
)

from ..calculations.nutrition import calculate_bmr, calculate_nutrition_targets, calculate_daily_nutrition
from ..calculations.hydration import calculate_hydration_target_ml, calculate_hydration_status
from ..calculations.readiness import calculate_readiness
from ..calculations.recovery import calculate_recovery
from ..calculations.fatigue import calculate_fatigue_risk

from .workout_scheduler import schedule_running_workout
from .meal_scheduler import schedule_meals
from .hydration_scheduler import schedule_hydration
from .recovery_scheduler import schedule_recovery_events
from .timeline_validator import validate_and_merge_timeline

def serialize_daily_plan(plan: DailyPlan) -> dict:
    """Serialize full DailyPlan with all scheduled events and detailed nested objects."""
    events_data = []
    for ev in plan.events:
        item: dict[str, Any] = {
            "id": ev.id,
            "daily_plan_id": ev.daily_plan_id,
            "event_type": ev.event_type,
            "title": ev.title,
            "description": ev.description,
            "start_time": ev.start_time,
            "end_time": ev.end_time,
            "status": ev.status,
            "priority": ev.priority,
            "reason": ev.reason,
            "source_metrics": ev.source_metrics or {},
            "completed_at": ev.completed_at.isoformat() if ev.completed_at else None,
            "actual_notes": ev.actual_notes,
            "workout": None,
            "meal": None,
            "hydration": None,
        }

        if ev.workout:
            item["workout"] = {
                "id": ev.workout.id,
                "workout_type": ev.workout.workout_type,
                "planned_duration": ev.workout.planned_duration,
                "planned_distance": ev.workout.planned_distance,
                "target_rpe": ev.workout.target_rpe,
                "warmup": ev.workout.warmup,
                "main_workout": ev.workout.main_workout,
                "cooldown": ev.workout.cooldown,
                "workout_objective": ev.workout.workout_objective,
                "actual_duration": ev.workout.actual_duration,
                "actual_distance": ev.workout.actual_distance,
                "actual_rpe": ev.workout.actual_rpe,
            }

        if ev.meal:
            items_list = []
            for m_item in ev.meal.items:
                items_list.append({
                    "id": m_item.id,
                    "food_id": m_item.food_id,
                    "food_name": m_item.food.food_name if m_item.food else "Food",
                    "category": m_item.food.category if m_item.food else "General",
                    "planned_quantity": m_item.planned_quantity,
                    "serving_unit": m_item.serving_unit,
                    "planned_nutrients": m_item.planned_nutrients or {},
                    "actual_quantity": m_item.actual_quantity,
                })

            item["meal"] = {
                "id": ev.meal.id,
                "meal_type": ev.meal.meal_type,
                "planned_calories": ev.meal.planned_calories,
                "planned_protein": ev.meal.planned_protein,
                "planned_carbohydrates": ev.meal.planned_carbohydrates,
                "planned_fat": ev.meal.planned_fat,
                "planned_fiber": ev.meal.planned_fiber,
                "actual_calories": ev.meal.actual_calories,
                "actual_protein": ev.meal.actual_protein,
                "actual_carbohydrates": ev.meal.actual_carbohydrates,
                "actual_fat": ev.meal.actual_fat,
                "actual_fiber": ev.meal.actual_fiber,
                "items": items_list,
            }

        if ev.hydration:
            item["hydration"] = {
                "id": ev.hydration.id,
                "planned_amount_ml": ev.hydration.planned_amount_ml,
                "actual_amount_ml": ev.hydration.actual_amount_ml,
            }

        events_data.append(item)

    return {
        "id": plan.id,
        "athlete_id": plan.athlete_id,
        "plan_date": plan.plan_date.isoformat(),
        "status": plan.status,
        "readiness_score": plan.readiness_score,
        "recovery_score": plan.recovery_score,
        "bmr": plan.bmr,
        "tdee": plan.tdee,
        "targets": {
            "calories": plan.calorie_target,
            "protein_g": plan.protein_target,
            "carbohydrates_g": plan.carbohydrate_target,
            "fat_g": plan.fat_target,
            "fiber_g": plan.fiber_target,
            "hydration_ml": plan.hydration_target,
        },
        "warnings": plan.warnings or [],
        "generated_at": plan.generated_at.isoformat() if plan.generated_at else None,
        "updated_at": plan.updated_at.isoformat() if plan.updated_at else None,
        "events": events_data,
    }


def compute_targets_for_athlete(
    athlete: Athlete,
    checkin: DailyCheckin | None,
    recent_activities: list[RunningActivity],
) -> dict:
    """Calculate BMR, TDEE, Calorie target, Macronutrients, and Hydration targets."""
    weight = float(athlete.weight_kg)
    bmr = calculate_bmr(weight, athlete.height_cm, athlete.age, athlete.gender)

    # Activity factor calibrated to runner baseline
    # 1.35 sedentary/light runner baseline + running energy expenditure
    today_load = sum(float(a.duration_minutes or 0) * float(a.rpe or 0) for a in recent_activities)
    exercise_kcal = today_load * 0.45
    tdee = round(bmr * 1.35 + exercise_kcal, 1)

    # Goal adjustment from health profile or athlete model
    goals_list = []
    if athlete and getattr(athlete, "health_profile", None) and athlete.health_profile.fitness_goals:
        goals_list = [g.lower() for g in athlete.health_profile.fitness_goals]

    body_goal = (athlete.body_composition_goal or "maintenance").lower()
    if any("fat" in g or "loss" in g or "weight" in g for g in goals_list) or "fat_loss" in body_goal:
        target_calories = max(1600.0, tdee - 300.0)
    elif any("muscle" in g or "strength" in g for g in goals_list) or "lean_muscle" in body_goal:
        target_calories = tdee + 250.0
    else:
        target_calories = tdee

    # Protein: 1.6 - 1.8 g/kg
    protein_g = round(weight * 1.7, 1)

    # Carbs: 5.0 to 7.5 g/kg scaled with training load
    if today_load >= 500:
        carb_factor = 7.5
    elif today_load >= 300:
        carb_factor = 6.5
    else:
        carb_factor = 5.0
    carbs_g = round(weight * carb_factor, 1)

    # Fat: 1.0 g/kg
    fat_g = round(weight * 1.0, 1)

    # Fiber
    fiber_g = 30.0

    # Hydration target
    run_mins = sum(float(a.duration_minutes or 0) for a in recent_activities)
    avg_rpe = (
        sum(float(a.rpe or 0) for a in recent_activities) / len(recent_activities)
        if recent_activities
        else 0.0
    )
    hydration_target = calculate_hydration_target_ml(weight, run_mins, avg_rpe)

    return {
        "bmr": bmr,
        "tdee": tdee,
        "calories": round(target_calories),
        "protein_g": protein_g,
        "carbohydrates_g": carbs_g,
        "fat_g": fat_g,
        "fiber_g": fiber_g,
        "hydration_ml": hydration_target,
    }


def generate_daily_schedule(
    db: Session,
    athlete_id: int,
    plan_date: date,
    preserve_completed: bool = False,
) -> dict:
    """
    Central automatic schedule generator.
    Produces personalized running workout, meals, hydration, and recovery timeline.
    Persists plan into MySQL and returns serialized structure. Strictly no AI.
    """
    athlete = db.get(Athlete, athlete_id)
    if not athlete:
        raise ValueError(f"Athlete id {athlete_id} not found")

    # 1. Load check-in for plan_date
    checkin = db.scalar(
        select(DailyCheckin).where(
            DailyCheckin.athlete_id == athlete_id,
            DailyCheckin.date == plan_date,
        )
    )

    # 2. Load recent 7d activities and checkins
    activities_7d = db.scalars(
        select(RunningActivity)
        .where(
            RunningActivity.athlete_id == athlete_id,
            RunningActivity.date >= (plan_date - timedelta(days=6)),
            RunningActivity.date <= plan_date,
        )
        .order_by(RunningActivity.date.desc())
    ).all()

    checkins_history = db.scalars(
        select(DailyCheckin)
        .where(
            DailyCheckin.athlete_id == athlete_id,
            DailyCheckin.date <= plan_date,
        )
        .order_by(DailyCheckin.date.desc())
        .limit(2)
    ).all()

    fatigue_res = calculate_fatigue_risk(checkins_history, activities_7d)

    # 3. Calculate Targets
    targets = compute_targets_for_athlete(athlete, checkin, activities_7d)

    # 4. Running workout selection
    all_plans = db.scalars(select(WorkoutPlan)).all()
    workout_event = schedule_running_workout(
        athlete, checkin, fatigue_res, all_plans, activities_7d, plan_date
    )

    # 5. Predefined food database query & meal scheduling
    all_foods = db.scalars(select(Food)).all()
    all_templates = db.scalars(select(MealTemplate)).all()
    meal_schedule = schedule_meals(
        athlete, targets, workout_event, all_foods, all_templates, plan_date
    )

    # 6. Hydration scheduling
    today_hydration = db.scalars(
        select(Hydration).where(
            Hydration.athlete_id == athlete_id,
            Hydration.date == plan_date,
        )
    ).all()
    consumed_water_ml = sum(float(h.amount_ml or 0) for h in today_hydration)
    hydration_events = schedule_hydration(
        athlete, targets["hydration_ml"], workout_event, consumed_water_ml
    )

    # 7. Recovery scheduling
    recovery_events = schedule_recovery_events(
        athlete, checkin, workout_event, fatigue_res
    )

    # 8. Merge and validate timeline
    merged_events = validate_and_merge_timeline(
        athlete,
        workout_event,
        meal_schedule["meals"],
        hydration_events,
        recovery_events,
    )

    # Combine warnings
    all_warnings = list(meal_schedule.get("warnings", []))
    if workout_event.get("safety_warning"):
        all_warnings.append(workout_event["safety_warning"])
    if checkin is None:
        all_warnings.append("Provisional Plan: Morning readiness check-in is pending.")

    plan_status = "provisional" if checkin is None else "generated"

    # 9. Persist into MySQL
    existing_plan = db.scalar(
        select(DailyPlan)
        .options(
            selectinload(DailyPlan.events).selectinload(ScheduledEvent.meal).selectinload(ScheduledMeal.items),
            selectinload(DailyPlan.events).selectinload(ScheduledEvent.workout),
            selectinload(DailyPlan.events).selectinload(ScheduledEvent.hydration),
        )
        .where(
            DailyPlan.athlete_id == athlete_id,
            DailyPlan.plan_date == plan_date,
        )
    )

    completed_events_to_keep: list[ScheduledEvent] = []

    if existing_plan:
        if preserve_completed:
            # Separate completed/skipped events that should NOT be wiped
            for ev in existing_plan.events:
                if ev.status in ["completed", "skipped"]:
                    completed_events_to_keep.append(ev)
                else:
                    db.delete(ev)
        else:
            # Full regeneration / overwrite requested
            db.delete(existing_plan)
            db.flush()
            existing_plan = None

    if not existing_plan:
        daily_plan = DailyPlan(
            athlete_id=athlete_id,
            plan_date=plan_date,
            readiness_score=checkin.readiness_score if (checkin and checkin.readiness_score is not None) else None,
            recovery_score=checkin.recovery_score if (checkin and checkin.recovery_score is not None) else None,
            bmr=targets["bmr"],
            tdee=targets["tdee"],
            calorie_target=targets["calories"],
            protein_target=targets["protein_g"],
            carbohydrate_target=targets["carbohydrates_g"],
            fat_target=targets["fat_g"],
            fiber_target=targets["fiber_g"],
            hydration_target=targets["hydration_ml"],
            status=plan_status,
            warnings=all_warnings,
        )
        db.add(daily_plan)
        db.flush()
    else:
        daily_plan = existing_plan
        daily_plan.readiness_score = checkin.readiness_score if (checkin and checkin.readiness_score is not None) else daily_plan.readiness_score
        daily_plan.recovery_score = checkin.recovery_score if (checkin and checkin.recovery_score is not None) else daily_plan.recovery_score
        daily_plan.bmr = targets["bmr"]
        daily_plan.tdee = targets["tdee"]
        daily_plan.calorie_target = targets["calories"]
        daily_plan.protein_target = targets["protein_g"]
        daily_plan.carbohydrate_target = targets["carbohydrates_g"]
        daily_plan.fat_target = targets["fat_g"]
        daily_plan.fiber_target = targets["fiber_g"]
        daily_plan.hydration_target = targets["hydration_ml"]
        daily_plan.status = plan_status
        daily_plan.warnings = all_warnings
        daily_plan.updated_at = datetime.utcnow()

    # Track times of preserved completed events so we don't recreate duplicate pending events
    completed_types_and_titles = {
        (ev.event_type, ev.title.lower()) for ev in completed_events_to_keep
    }

    # Add new generated events
    for ev_data in merged_events:
        # If preserving completed and an event of this type & title is already completed, skip generating new pending event
        if preserve_completed and (ev_data["event_type"], ev_data["title"].lower()) in completed_types_and_titles:
            continue

        sch_ev = ScheduledEvent(
            daily_plan_id=daily_plan.id,
            event_type=ev_data["event_type"],
            title=ev_data["title"],
            description=ev_data.get("description"),
            start_time=ev_data["start_time"],
            end_time=ev_data["end_time"],
            status="pending",
            priority=ev_data.get("priority", "medium"),
            reason=ev_data.get("reason", ""),
            source_metrics=ev_data.get("source_metrics"),
        )
        db.add(sch_ev)
        db.flush()

        # Child specialization
        if ev_data["event_type"] == "workout":
            sch_w = ScheduledWorkout(
                scheduled_event_id=sch_ev.id,
                workout_template_id=ev_data["plan"].id if ev_data.get("plan") else None,
                workout_type=ev_data.get("workout_type", "easy run"),
                planned_duration=int(ev_data.get("duration_minutes", 45)),
                planned_distance=ev_data.get("distance_km"),
                target_rpe=str(ev_data.get("target_rpe", "5")),
                warmup=ev_data.get("warmup", ""),
                main_workout=ev_data.get("main_workout", ""),
                cooldown=ev_data.get("cooldown", ""),
                workout_objective=ev_data.get("workout_objective"),
            )
            db.add(sch_w)

        elif ev_data["event_type"] == "meal":
            sch_m = ScheduledMeal(
                scheduled_event_id=sch_ev.id,
                meal_type=ev_data["meal_type"],
                planned_calories=float(ev_data.get("planned_calories", 0.0)),
                planned_protein=float(ev_data.get("planned_protein", 0.0)),
                planned_carbohydrates=float(ev_data.get("planned_carbohydrates", 0.0)),
                planned_fat=float(ev_data.get("planned_fat", 0.0)),
                planned_fiber=float(ev_data.get("planned_fiber", 0.0)),
            )
            db.add(sch_m)
            db.flush()

            for item_info in ev_data.get("items", []):
                sch_item = ScheduledMealItem(
                    scheduled_meal_id=sch_m.id,
                    food_id=item_info["food_id"],
                    planned_quantity=float(item_info["planned_quantity"]),
                    serving_unit=item_info["serving_unit"],
                    planned_nutrients=item_info.get("planned_nutrients"),
                )
                db.add(sch_item)

        elif ev_data["event_type"] == "hydration":
            sch_h = ScheduledHydration(
                scheduled_event_id=sch_ev.id,
                planned_amount_ml=float(ev_data["amount_ml"]),
                actual_amount_ml=0.0,
            )
            db.add(sch_h)

    db.commit()

    # Re-fetch with all joined relationships
    refreshed_plan = db.scalar(
        select(DailyPlan)
        .options(
            selectinload(DailyPlan.events).selectinload(ScheduledEvent.meal).selectinload(ScheduledMeal.items).selectinload(ScheduledMealItem.food),
            selectinload(DailyPlan.events).selectinload(ScheduledEvent.workout),
            selectinload(DailyPlan.events).selectinload(ScheduledEvent.hydration),
        )
        .where(DailyPlan.id == daily_plan.id)
    )

    return serialize_daily_plan(refreshed_plan)


def get_or_generate_plan(
    db: Session,
    athlete_id: int,
    plan_date: date,
) -> dict:
    """Get existing plan for plan_date or generate one if not present."""
    plan = db.scalar(
        select(DailyPlan)
        .options(
            selectinload(DailyPlan.events).selectinload(ScheduledEvent.meal).selectinload(ScheduledMeal.items).selectinload(ScheduledMealItem.food),
            selectinload(DailyPlan.events).selectinload(ScheduledEvent.workout),
            selectinload(DailyPlan.events).selectinload(ScheduledEvent.hydration),
        )
        .where(
            DailyPlan.athlete_id == athlete_id,
            DailyPlan.plan_date == plan_date,
        )
    )
    if not plan:
        return generate_daily_schedule(db, athlete_id, plan_date, preserve_completed=False)
    return serialize_daily_plan(plan)


def get_plan_nutrition_comparison(
    db: Session,
    athlete_id: int,
    plan_date: date,
) -> dict:
    """Compare planned nutrients from generated schedule against actual consumed logs."""
    plan_data = get_or_generate_plan(db, athlete_id, plan_date)
    actual_nut = calculate_daily_nutrition(db, athlete_id, plan_date)

    # Compute scheduled totals from plan events
    planned_macros = {
        "calories": 0.0,
        "protein": 0.0,
        "carbohydrates": 0.0,
        "fat": 0.0,
        "fiber": 0.0,
    }
    for ev in plan_data["events"]:
        if ev.get("meal"):
            m = ev["meal"]
            planned_macros["calories"] += m.get("planned_calories", 0.0)
            planned_macros["protein"] += m.get("planned_protein", 0.0)
            planned_macros["carbohydrates"] += m.get("planned_carbohydrates", 0.0)
            planned_macros["fat"] += m.get("planned_fat", 0.0)
            planned_fiber = m.get("planned_fiber") or 0.0
            planned_macros["fiber"] += planned_fiber

    targets = plan_data["targets"]
    actual_macros = actual_nut["macros"]

    return {
        "plan_date": plan_date.isoformat(),
        "targets": targets,
        "planned": {k: round(v, 1) for k, v in planned_macros.items()},
        "consumed": {
            "calories": actual_macros["calories"]["consumed"],
            "protein": actual_macros["protein"]["consumed"],
            "carbohydrates": actual_macros["carbohydrates"]["consumed"],
            "fat": actual_macros["fat"]["consumed"],
            "fiber": actual_macros["fiber"]["consumed"],
        },
        "remaining_planned": {
            "calories": max(0.0, round(planned_macros["calories"] - actual_macros["calories"]["consumed"], 1)),
            "protein": max(0.0, round(planned_macros["protein"] - actual_macros["protein"]["consumed"], 1)),
            "carbohydrates": max(0.0, round(planned_macros["carbohydrates"] - actual_macros["carbohydrates"]["consumed"], 1)),
            "fat": max(0.0, round(planned_macros["fat"] - actual_macros["fat"]["consumed"], 1)),
            "fiber": max(0.0, round(planned_macros["fiber"] - actual_macros["fiber"]["consumed"], 1)),
        },
        "actual_micronutrients": actual_nut.get("micronutrients", {}),
    }


def get_plan_progress(
    db: Session,
    athlete_id: int,
    plan_date: date,
) -> dict:
    """Return count and breakdown of completed, pending, skipped, and rescheduled events."""
    plan_data = get_or_generate_plan(db, athlete_id, plan_date)
    events = plan_data["events"]

    completed = [e for e in events if e["status"] == "completed"]
    pending = [e for e in events if e["status"] == "pending"]
    skipped = [e for e in events if e["status"] == "skipped"]
    rescheduled = [e for e in events if e["status"] == "rescheduled"]

    return {
        "plan_date": plan_date.isoformat(),
        "total_events": len(events),
        "completed_count": len(completed),
        "pending_count": len(pending),
        "skipped_count": len(skipped),
        "rescheduled_count": len(rescheduled),
        "completion_percentage": round(len(completed) / len(events) * 100, 1) if events else 0.0,
        "completed_events": completed,
        "pending_events": pending,
        "skipped_events": skipped,
        "rescheduled_events": rescheduled,
    }


def update_event_details(
    db: Session,
    athlete_id: int,
    event_id: int,
    update_data: dict,
) -> dict:
    """Update event status, start_time, end_time, or actual notes."""
    event = db.get(ScheduledEvent, event_id)
    if not event or event.daily_plan.athlete_id != athlete_id:
        raise ValueError("Event not found or unauthorized")

    if "status" in update_data:
        event.status = update_data["status"]
        if update_data["status"] == "completed":
            event.completed_at = datetime.utcnow()
    if "start_time" in update_data:
        event.start_time = update_data["start_time"]
    if "end_time" in update_data:
        event.end_time = update_data["end_time"]
    if "actual_notes" in update_data:
        event.actual_notes = update_data["actual_notes"]

    db.commit()
    db.refresh(event)

    return {"status": "ok", "event_id": event.id, "current_status": event.status}


def complete_scheduled_event(
    db: Session,
    athlete_id: int,
    event_id: int,
    actual_data: dict,
) -> dict:
    """
    Mark an event complete and record actual intake/performance in MySQL.
    Distinguishes planned vs actual, preserving planned target while tracking completion.
    """
    event = db.scalar(
        select(ScheduledEvent)
        .options(
            selectinload(ScheduledEvent.daily_plan),
            selectinload(ScheduledEvent.meal).selectinload(ScheduledMeal.items),
            selectinload(ScheduledEvent.workout),
            selectinload(ScheduledEvent.hydration),
        )
        .where(ScheduledEvent.id == event_id)
    )
    if not event or event.daily_plan.athlete_id != athlete_id:
        raise ValueError("Event not found or unauthorized")

    plan_date = event.daily_plan.plan_date
    event.status = "completed"
    event.completed_at = datetime.utcnow()
    event.actual_notes = actual_data.get("notes") or event.actual_notes

    # 1. Workout Completion
    if event.workout:
        actual_dur = float(actual_data.get("actual_duration") or event.workout.planned_duration)
        actual_dist = (
            float(actual_data["actual_distance"])
            if "actual_distance" in actual_data and actual_data["actual_distance"] is not None
            else event.workout.planned_distance
        )
        actual_rpe = int(actual_data.get("actual_rpe") or 5)

        event.workout.actual_duration = actual_dur
        event.workout.actual_distance = actual_dist
        event.workout.actual_rpe = actual_rpe

        # Log into running_activities table if not already logged
        running_act = RunningActivity(
            athlete_id=athlete_id,
            date=plan_date,
            start_time=event.start_time,
            duration_minutes=actual_dur,
            distance_km=actual_dist,
            rpe=actual_rpe,
            workout_type=event.workout.workout_type,
            notes=f"Completed scheduled workout: {event.title}. {actual_data.get('notes', '')}",
        )
        db.add(running_act)

    # 2. Meal Completion
    elif event.meal:
        actual_cals = actual_data.get("actual_calories")
        event.meal.actual_calories = float(actual_cals) if actual_cals is not None else event.meal.planned_calories
        event.meal.actual_protein = float(actual_data.get("actual_protein") or event.meal.planned_protein)
        event.meal.actual_carbohydrates = float(actual_data.get("actual_carbohydrates") or event.meal.planned_carbohydrates)
        event.meal.actual_fat = float(actual_data.get("actual_fat") or event.meal.planned_fat)
        event.meal.actual_fiber = float(actual_data.get("actual_fiber") or event.meal.planned_fiber)

        # Log into meal_logs and meal_log_items
        m_log = MealLog(
            athlete_id=athlete_id,
            date=plan_date,
            meal_type=event.meal.meal_type,
            notes=f"Completed scheduled meal: {event.title}",
        )
        db.add(m_log)
        db.flush()

        mult_ratio = (
            float(event.meal.actual_calories) / float(event.meal.planned_calories)
            if event.meal.planned_calories and event.meal.planned_calories > 0
            else 1.0
        )
        for item in event.meal.items:
            m_log_item = MealLogItem(
                meal_log_id=m_log.id,
                food_id=item.food_id,
                quantity=item.planned_quantity,
                serving_multiplier=round(mult_ratio, 3),
            )
            db.add(m_log_item)

    # 3. Hydration Completion
    elif event.hydration:
        actual_ml = float(actual_data.get("actual_amount_ml") or event.hydration.planned_amount_ml)
        event.hydration.actual_amount_ml = actual_ml

        hyd_record = Hydration(
            athlete_id=athlete_id,
            date=plan_date,
            amount_ml=actual_ml,
        )
        db.add(hyd_record)

    db.commit()

    return {"status": "ok", "event_id": event.id, "event_status": "completed"}
