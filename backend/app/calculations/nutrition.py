from __future__ import annotations
from datetime import date
from typing import Any
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from ..models.athlete import Athlete
from ..models.running import RunningActivity
from ..models.meal import MealLog, MealLogItem

def calculate_bmr(weight_kg: float, height_cm: float | None = None, age: int | None = None, gender: str | None = None) -> float:
    """Calculate Basal Metabolic Rate using the Mifflin-St Jeor formula."""
    w = float(weight_kg)
    h = float(height_cm) if height_cm else 175.0
    a = float(age) if age else 25.0
    is_female = bool(gender and gender.lower().startswith("f"))
    
    if is_female:
        return round(10.0 * w + 6.25 * h - 5.0 * a - 161.0, 1)
    return round(10.0 * w + 6.25 * h - 5.0 * a + 5.0, 1)

def calculate_nutrition_targets(athlete: Athlete, activities: list[RunningActivity]) -> dict:
    """Calculate personalized daily macro targets calibrated for running athletes."""
    weight = float(athlete.weight_kg)
    bmr = calculate_bmr(weight, athlete.height_cm, athlete.age, athlete.gender)
    
    # Calculate today's training load from running activities
    today_load = sum(float(a.duration_minutes or 0) * float(a.rpe or 0) for a in activities)
    
    # Running energy expenditure estimate: ~0.45 kcal per AU of training load
    exercise_kcal = today_load * 0.45
    target_calories = round(bmr * 1.35 + exercise_kcal)

    # Protein: 1.6 to 1.8 g/kg for running athletes
    protein_g = round(weight * 1.6, 1)

    # Carbohydrates: scaled with running workload
    # 5.0 g/kg for easy/rest; 6.5 g/kg for moderate; 7.5 g/kg for high training load (>500 AU)
    if today_load >= 500:
        carb_factor = 7.5
    elif today_load >= 300:
        carb_factor = 6.5
    else:
        carb_factor = 5.0
    carbs_g = round(weight * carb_factor, 1)

    # Fat: 1.0 g/kg
    fat_g = round(weight * 1.0, 1)

    # Dietary fiber target
    fiber_g = 30.0

    return {
        "bmr": bmr,
        "training_load": round(today_load, 1),
        "calories": target_calories,
        "protein_g": protein_g,
        "carbohydrates_g": carbs_g,
        "fat_g": fat_g,
        "fiber_g": fiber_g,
    }

def calculate_daily_nutrition(db: Session, athlete_id: int, day: date) -> dict:
    """Aggregate actual consumed nutrients from logged foods and compare against athlete targets."""
    logs = db.scalars(
        select(MealLog)
        .options(selectinload(MealLog.items).selectinload(MealLogItem.food))
        .where(MealLog.athlete_id == athlete_id, MealLog.date == day)
    ).all()

    athlete = db.get(Athlete, athlete_id)
    if not athlete:
        raise ValueError("Athlete not found")

    today_acts = db.scalars(
        select(RunningActivity).where(RunningActivity.athlete_id == athlete_id, RunningActivity.date == day)
    ).all()

    targets = calculate_nutrition_targets(athlete, today_acts)

    macro_keys = ["calories", "protein_g", "carbohydrates_g", "fat_g", "fiber_g"]
    micro_keys = [
        "calcium_mg", "iron_mg", "magnesium_mg", "potassium_mg", "sodium_mg", "zinc_mg",
        "vitamin_d_mcg", "vitamin_c_mg", "vitamin_b12_mcg", "folate_mcg"
    ]
    other_keys = ["sugar_g", "cholesterol_mg", "saturated_fat_g"]

    all_keys = macro_keys + micro_keys + other_keys
    totals: dict[str, float] = {k: 0.0 for k in all_keys}
    has_data: dict[str, bool] = {k: False for k in all_keys}

    for log in logs:
        for item in log.items:
            food = item.food
            multiplier = float(item.quantity or 1.0) * float(item.serving_multiplier or 1.0)
            for k in all_keys:
                val = getattr(food, k, None)
                if val is not None:
                    totals[k] += float(val) * multiplier
                    has_data[k] = True

    macros = {
        "calories": {
            "consumed": int(round(totals["calories"])),
            "target": targets["calories"],
            "remaining": max(0, targets["calories"] - int(round(totals["calories"]))),
        },
        "protein": {
            "consumed": round(totals["protein_g"], 1),
            "target": targets["protein_g"],
            "remaining": round(max(0.0, targets["protein_g"] - totals["protein_g"]), 1),
        },
        "carbohydrates": {
            "consumed": round(totals["carbohydrates_g"], 1),
            "target": targets["carbohydrates_g"],
            "remaining": round(max(0.0, targets["carbohydrates_g"] - totals["carbohydrates_g"]), 1),
        },
        "fat": {
            "consumed": round(totals["fat_g"], 1),
            "target": targets["fat_g"],
            "remaining": round(max(0.0, targets["fat_g"] - totals["fat_g"]), 1),
        },
        "fiber": {
            "consumed": round(totals["fiber_g"], 1),
            "target": targets["fiber_g"],
            "remaining": round(max(0.0, targets["fiber_g"] - totals["fiber_g"]), 1),
        },
    }

    # Format micronutrients: return NULL/None if no data was logged, do NOT invent zero
    micronutrients = {
        k: (round(totals[k], 2) if has_data[k] else None)
        for k in micro_keys
    }

    return {
        "date": str(day),
        "meal_count": len(logs),
        "targets": targets,
        "macros": macros,
        "micronutrients": micronutrients,
        "other": {k: (round(totals[k], 2) if has_data[k] else None) for k in other_keys},
    }
