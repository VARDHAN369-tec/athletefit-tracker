from __future__ import annotations
from typing import Any
from ..models.athlete import Athlete
from ..models.meal import MealTemplate

def recommend_nutrition_plan(
    athlete: Athlete,
    daily_nutrition: dict,
    templates: list[MealTemplate],
    today_load: float = 0.0,
) -> list[dict]:
    """Generate deterministic, rule-based nutritional recommendations from predefined meal templates. No AI."""
    recommendations = []
    macros = daily_nutrition.get("macros", {})
    protein_rem = macros.get("protein", {}).get("remaining", 0.0)
    carbs_rem = macros.get("carbohydrates", {}).get("remaining", 0.0)
    calories_rem = macros.get("calories", {}).get("remaining", 0.0)
    diet_pref = (athlete.dietary_preference or "").lower()
    allergies = (athlete.allergies or "").lower()

    # Filter templates respecting dietary preference and allergies
    suitable_templates = []
    for t in templates:
        name_desc = f"{t.name} {t.description or ''} {t.suitable_for or ''}".lower()
        if "veg" in diet_pref and "non-veg" not in diet_pref:
            if "chicken" in name_desc or "fish" in name_desc or "egg" in name_desc:
                continue
        if allergies and any(allergen.strip() in name_desc for allergen in allergies.split(",")):
            continue
        suitable_templates.append(t)

    # RULE 1: Protein deficit recommendation
    if protein_rem > 25.0:
        # Find high-protein template
        protein_template = next(
            (t for t in suitable_templates if "protein" in t.name.lower() or "chicken" in t.name.lower() or "paneer" in t.name.lower() or "dal" in t.name.lower()),
            suitable_templates[0] if suitable_templates else None
        )
        recommendations.append({
            "category": "nutrition",
            "recommendation": f"Fuel with predefined template: '{protein_template.name}'" if protein_template else "Consume a predefined protein source.",
            "reason": f"You have {protein_rem}g of protein remaining to meet your running recovery target ({macros.get('protein', {}).get('target')}g).",
            "priority": "high",
            "source_metrics": {
                "protein_remaining_g": protein_rem,
                "protein_target_g": macros.get("protein", {}).get("target"),
            },
            "template_id": protein_template.id if protein_template else None,
        })

    # RULE 2: High running load carb replenishment
    if today_load >= 350.0 and carbs_rem > 50.0:
        carb_template = next(
            (t for t in suitable_templates if "oats" in t.name.lower() or "rice" in t.name.lower() or "poha" in t.name.lower()),
            suitable_templates[0] if suitable_templates else None
        )
        recommendations.append({
            "category": "nutrition",
            "recommendation": f"Replenish glycogen with predefined template: '{carb_template.name}'" if carb_template else "Prioritize complex carbohydrates.",
            "reason": f"Today's running load of {round(today_load)} AU depleted muscle glycogen; {carbs_rem}g of carbohydrate target remains.",
            "priority": "medium",
            "source_metrics": {
                "today_training_load": round(today_load),
                "carbohydrates_remaining_g": carbs_rem,
            },
            "template_id": carb_template.id if carb_template else None,
        })

    # RULE 3: Overall calorie target status
    if calories_rem > 500:
        recommendations.append({
            "category": "nutrition",
            "recommendation": "Distribute remaining fuel across dinner or post-workout meals.",
            "reason": f"Caloric intake is {calories_rem} kcal below target; adequate energy availability protects against overtraining.",
            "priority": "medium",
            "source_metrics": {"calories_remaining": calories_rem},
            "template_id": None,
        })
    elif calories_rem == 0:
        recommendations.append({
            "category": "nutrition",
            "recommendation": "Daily caloric target achieved.",
            "reason": "You have met today's energy expenditure target.",
            "priority": "low",
            "source_metrics": {"calories_consumed": macros.get("calories", {}).get("consumed")},
            "template_id": None,
        })

    return recommendations
