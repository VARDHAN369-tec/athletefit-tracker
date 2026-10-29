from __future__ import annotations
from datetime import date
from typing import Any
from ..models.athlete import Athlete
from ..models.food import Food
from ..models.meal import MealTemplate

ALLERGEN_KEYWORDS: dict[str, list[str]] = {
    "dairy": ["curd", "milk", "paneer", "yogurt", "cheese", "butter"],
    "milk": ["curd", "milk", "paneer", "yogurt"],
    "lactose": ["curd", "milk", "paneer", "yogurt"],
    "nut": ["almond", "peanut", "walnut", "cashew"],
    "nuts": ["almond", "peanut", "walnut", "cashew"],
    "peanut": ["peanut"],
    "peanuts": ["peanut"],
    "gluten": ["oats", "bread", "roti", "upma", "wheat"],
    "wheat": ["bread", "roti", "upma", "wheat"],
    "egg": ["egg"],
    "eggs": ["egg"],
    "fish": ["fish", "salmon"],
    "seafood": ["fish", "salmon"],
    "soy": ["tofu", "soya"],
}

NON_VEG_KEYWORDS = ["chicken", "fish", "salmon", "curry", "meat", "pork", "beef", "turkey"]

def is_food_eligible(food: Food, dietary_pref: str, allergies_list: list[str]) -> bool:
    name_lower = (food.food_name or "").lower()
    cat_lower = (food.category or "").lower()

    # Dietary preference check
    is_veg = "veg" in dietary_pref and "non" not in dietary_pref
    is_vegan = "vegan" in dietary_pref

    if is_vegan:
        if any(w in name_lower for w in NON_VEG_KEYWORDS) or cat_lower == "protein" and "chicken" in name_lower:
            return False
        if any(w in name_lower for w in ["egg", "curd", "milk", "paneer", "yogurt", "honey"]):
            return False

    elif is_veg:
        if any(w in name_lower for w in NON_VEG_KEYWORDS):
            return False

    # Allergen check
    for allergy in allergies_list:
        allergy = allergy.strip().lower()
        if not allergy or allergy == "none":
            continue
        keywords = ALLERGEN_KEYWORDS.get(allergy, [allergy])
        if any(kw in name_lower or kw in cat_lower for kw in keywords):
            return False

    return True

def calculate_item_nutrients(food: Food, quantity: float) -> dict:
    q = float(quantity)
    keys = [
        "calories", "protein_g", "carbohydrates_g", "fat_g", "fiber_g",
        "sugar_g", "calcium_mg", "iron_mg", "magnesium_mg", "potassium_mg",
        "sodium_mg", "zinc_mg", "vitamin_d_mcg", "vitamin_c_mg",
        "vitamin_b12_mcg", "folate_mcg"
    ]
    res: dict[str, float | None] = {}
    for k in keys:
        val = getattr(food, k, None)
        if val is not None:
            res[k] = round(float(val) * q, 2)
        else:
            res[k] = None
    return res

def schedule_meals(
    athlete: Athlete,
    targets: dict,
    workout_event: dict | None,
    foods: list[Food],
    templates: list[MealTemplate],
    plan_date: date,
) -> dict:
    """
    Select foods from predefined MySQL database and schedule meals across the day
    to approach athlete's calculated macro targets with athletic nutrient timing. Strictly no AI.
    """
    dietary_pref = (athlete.dietary_preference or "non-vegetarian").lower()
    allergies_raw = (athlete.allergies or "").lower()
    allergies_list = [a.strip() for a in allergies_raw.split(",") if a.strip()]

    # Filter eligible foods
    eligible_foods = [f for f in foods if is_food_eligible(f, dietary_pref, allergies_list)]
    foods_by_name = {f.food_name.lower(): f for f in eligible_foods}

    warnings: list[str] = []
    if len(eligible_foods) < 15:
        warnings.append(
            f"Predefined food database has limited eligible items ({len(eligible_foods)} foods) "
            f"under athlete constraints (diet: '{athlete.dietary_preference}', allergies: '{athlete.allergies}'). "
            "Nutritional targets may have coverage gaps."
        )

    # Determine workout timing relative to meals
    workout_start = workout_event.get("start_time", "07:00") if workout_event else "07:00"
    is_rest_day = workout_event is None or workout_event.get("workout_type") in ["rest/recovery"]
    workout_hour = int(workout_start.split(":")[0]) if ":" in workout_start else 7

    # Define meal slots
    if is_rest_day:
        slots = [
            {"slot": "Breakfast", "start": "08:00", "end": "08:45", "target_pct": 0.25, "reason": "Balanced morning fuel with complex carbs, complete protein, and micronutrients."},
            {"slot": "Mid-morning snack", "start": "11:00", "end": "11:30", "target_pct": 0.10, "reason": "Sustained energy and fruit vitamins between morning and midday."},
            {"slot": "Lunch", "start": "13:00", "end": "13:45", "target_pct": 0.30, "reason": "Hearty midday meal for glycogen replenishment and tissue maintenance."},
            {"slot": "Evening snack", "start": "16:30", "end": "17:00", "target_pct": 0.10, "reason": "Mid-afternoon metabolic bridge to maintain stable blood glucose."},
            {"slot": "Dinner", "start": "19:45", "end": "20:30", "target_pct": 0.25, "reason": "Slow-release protein and minerals for overnight recovery and sound sleep."},
        ]
    elif workout_hour < 11:
        # Morning run
        slots = [
            {"slot": "Pre-run snack", "start": "06:15", "end": "06:40", "target_pct": 0.10, "reason": "Fast-digesting simple carbs 30-45 minutes before running to top off liver glycogen without GI distress."},
            {"slot": "Post-run breakfast", "start": "08:15", "end": "08:50", "target_pct": 0.25, "reason": "3:1 carbohydrate-to-protein ratio in the immediate post-run window to stimulate glycogen resynthesis and myofibrillar repair."},
            {"slot": "Mid-morning snack", "start": "11:00", "end": "11:25", "target_pct": 0.10, "reason": "Nutrient-dense snack supporting sustained hydration and cellular energy."},
            {"slot": "Lunch", "start": "13:00", "end": "13:45", "target_pct": 0.25, "reason": "Complete complex carbs and lean protein supporting training adaptation."},
            {"slot": "Evening snack", "start": "16:30", "end": "17:00", "target_pct": 0.10, "reason": "Light fruit/dairy snack stabilizing glycemic control before evening."},
            {"slot": "Dinner", "start": "19:45", "end": "20:30", "target_pct": 0.20, "reason": "Nutritious recovery dinner providing slow-digesting protein and anti-inflammatory vegetables for restorative sleep."},
        ]
    else:
        # Afternoon or evening run
        slots = [
            {"slot": "Breakfast", "start": "07:30", "end": "08:15", "target_pct": 0.25, "reason": "Energy-rich breakfast laying the aerobic metabolic foundation for the day."},
            {"slot": "Mid-morning snack", "start": "10:30", "end": "11:00", "target_pct": 0.10, "reason": "Light whole food fuel between breakfast and lunch."},
            {"slot": "Lunch", "start": "12:45", "end": "13:30", "target_pct": 0.25, "reason": "Substantial carbohydrate and protein meal providing sustained muscle glycogen for the later workout."},
            {"slot": "Pre-run snack", "start": "16:30", "end": "17:00", "target_pct": 0.10, "reason": "Easily absorbable carbohydrates to ensure high blood glucose right before training."},
            {"slot": "Dinner / Post-run meal", "start": "19:45", "end": "20:30", "target_pct": 0.30, "reason": "Post-exercise recovery dinner restoring depleted glycogen and providing essential amino acids for nocturnal repair."},
        ]

    # Pre-select food candidates for each slot based on verified food availability
    def pick_first_available(names: list[str]) -> Food | None:
        for n in names:
            if n.lower() in foods_by_name:
                return foods_by_name[n.lower()]
        return None

    # Fallback pools by category
    def pick_by_category(cat: str) -> Food | None:
        for f in eligible_foods:
            if f.category.lower() == cat.lower():
                return f
        return eligible_foods[0] if eligible_foods else None

    target_cal_total = float(targets.get("calories", 2500.0))
    target_pro_total = float(targets.get("protein_g", 120.0))

    scheduled_meals = []
    total_planned = {
        "calories": 0.0,
        "protein_g": 0.0,
        "carbohydrates_g": 0.0,
        "fat_g": 0.0,
        "fiber_g": 0.0,
    }

    for slot_info in slots:
        slot_name = slot_info["slot"]
        slot_cal_target = target_cal_total * slot_info["target_pct"]

        chosen_items: list[tuple[Food, float]] = []

        if slot_name == "Pre-run snack":
            # Quick carbs: banana, honey, whole wheat bread, or orange
            f_carb = pick_first_available(["banana", "whole wheat bread", "orange", "apple"]) or pick_by_category("fruit")
            f_sweet = pick_first_available(["honey", "banana"]) or pick_by_category("sweetener")
            if f_carb:
                chosen_items.append((f_carb, 1.0))
            if f_sweet and f_sweet != f_carb:
                chosen_items.append((f_sweet, 1.0))

        elif "breakfast" in slot_name.lower():
            # Base carb + protein + fruit
            f_carb = pick_first_available(["oats", "poha", "idli", "whole wheat bread", "upma"]) or pick_by_category("cereal")
            f_prot = pick_first_available(["egg", "greek yogurt", "plain curd", "milk", "tofu"]) or pick_by_category("dairy")
            f_fruit = pick_first_available(["banana", "orange", "apple"]) or pick_by_category("fruit")
            if f_carb: chosen_items.append((f_carb, 1.5))
            if f_prot: chosen_items.append((f_prot, 1.5))
            if f_fruit: chosen_items.append((f_fruit, 1.0))

        elif "mid-morning" in slot_name.lower():
            # Light snack: fruit + nuts or curd
            f_fruit = pick_first_available(["apple", "orange", "banana"]) or pick_by_category("fruit")
            f_nut = pick_first_available(["almonds", "chia seeds", "peanut butter", "plain curd"]) or pick_by_category("nuts")
            if f_fruit: chosen_items.append((f_fruit, 1.0))
            if f_nut: chosen_items.append((f_nut, 1.0))

        elif "lunch" in slot_name.lower():
            # Rice/roti + protein (chicken/dal/chickpeas) + vegetable
            f_grain = pick_first_available(["cooked white rice", "cooked brown rice", "whole wheat roti"]) or pick_by_category("grain")
            f_prot = pick_first_available(["chicken breast", "cooked dal", "cooked chickpeas", "paneer", "tofu"]) or pick_by_category("protein")
            f_veg = pick_first_available(["spinach cooked", "mixed vegetables", "sambar"]) or pick_by_category("vegetable")
            if f_grain: chosen_items.append((f_grain, 1.5))
            if f_prot: chosen_items.append((f_prot, 1.5))
            if f_veg: chosen_items.append((f_veg, 1.0))

        elif "evening snack" in slot_name.lower():
            # Sweet potato, curd, fruit, or peanut butter bread
            f_snack = pick_first_available(["sweet potato", "plain curd", "peanut butter", "orange", "banana"]) or pick_by_category("vegetable")
            f_bread = pick_first_available(["whole wheat bread", "banana", "apple"]) or pick_by_category("grain")
            if f_snack: chosen_items.append((f_snack, 1.0))
            if f_bread and f_bread != f_snack: chosen_items.append((f_bread, 1.0))

        else:
            # Dinner: roti/rice + dal/paneer/fish + vegetable
            f_grain = pick_first_available(["whole wheat roti", "cooked brown rice", "cooked white rice"]) or pick_by_category("grain")
            f_prot = pick_first_available(["fish curry", "salmon cooked", "paneer", "cooked dal", "tofu", "cooked chickpeas"]) or pick_by_category("protein")
            f_veg = pick_first_available(["spinach cooked", "mixed vegetables"]) or pick_by_category("vegetable")
            if f_grain: chosen_items.append((f_grain, 2.0))
            if f_prot: chosen_items.append((f_prot, 1.25))
            if f_veg: chosen_items.append((f_veg, 1.0))

        # Deduplicate chosen items in this meal
        seen_ids = set()
        unique_items = []
        for food, qty in chosen_items:
            if food.id not in seen_ids:
                seen_ids.add(food.id)
                unique_items.append((food, qty))

        # Portion scaling: scale quantities to approach slot_cal_target within reasonable multiplier [0.5, 2.5]
        base_cals = sum(float(f.calories or 0) * q for f, q in unique_items)
        if base_cals > 0:
            scale = slot_cal_target / base_cals
            # clamp scale between 0.6 and 2.0
            scale = max(0.6, min(2.0, scale))
        else:
            scale = 1.0

        meal_items_data = []
        meal_totals = {
            "calories": 0.0,
            "protein_g": 0.0,
            "carbohydrates_g": 0.0,
            "fat_g": 0.0,
            "fiber_g": 0.0,
        }

        for food, initial_qty in unique_items:
            final_qty = round(max(0.5, min(3.0, initial_qty * scale)), 2)
            nutrients = calculate_item_nutrients(food, final_qty)
            meal_items_data.append({
                "food_id": food.id,
                "food_name": food.food_name,
                "category": food.category,
                "serving_unit": food.serving_unit,
                "serving_description": food.serving_description,
                "planned_quantity": final_qty,
                "planned_nutrients": nutrients,
            })
            meal_totals["calories"] += nutrients["calories"] or 0.0
            meal_totals["protein_g"] += nutrients["protein_g"] or 0.0
            meal_totals["carbohydrates_g"] += nutrients["carbohydrates_g"] or 0.0
            meal_totals["fat_g"] += nutrients["fat_g"] or 0.0
            meal_totals["fiber_g"] += nutrients["fiber_g"] or 0.0

        for k in total_planned:
            total_planned[k] += meal_totals[k]

        scheduled_meals.append({
            "meal_type": slot_name,
            "title": f"Meal: {slot_name}",
            "start_time": slot_info["start"],
            "end_time": slot_info["end"],
            "reason": slot_info["reason"],
            "planned_calories": round(meal_totals["calories"], 1),
            "planned_protein": round(meal_totals["protein_g"], 1),
            "planned_carbohydrates": round(meal_totals["carbohydrates_g"], 1),
            "planned_fat": round(meal_totals["fat_g"], 1),
            "planned_fiber": round(meal_totals["fiber_g"], 1),
            "items": meal_items_data,
        })

    # Validate difference against targets
    target_cal = float(targets.get("calories", 2500.0))
    if total_planned["calories"] < target_cal * 0.75:
        warnings.append(
            f"Scheduled meal intake ({round(total_planned['calories'])} kcal) is below daily target ({round(target_cal)} kcal) "
            "due to athlete dietary restrictions or portion bounds. Additional predefined food items recommended."
        )

    return {
        "meals": scheduled_meals,
        "total_planned": {k: round(v, 1) for k, v in total_planned.items()},
        "targets": targets,
        "warnings": warnings,
    }
