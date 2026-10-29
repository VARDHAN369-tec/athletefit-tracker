from datetime import date
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from ..database import get_db
from ..deps import current_athlete
from ..models.athlete import Athlete
from ..models.food import Food
from ..models.meal import MealTemplate, MealTemplateItem, MealLog, MealLogItem
from ..schemas.meal import MealIn, MealTemplateOut, MealTemplateItemOut
from ..calculations.nutrition import calculate_daily_nutrition

router = APIRouter(prefix="/api", tags=["meals"])

def serialize_template(t: MealTemplate) -> dict:
    total_cal = 0.0
    total_pro = 0.0
    total_carb = 0.0
    total_fat = 0.0
    items_out = []

    for item in t.items:
        f = item.food
        mult = float(item.quantity) * float(item.serving_multiplier)
        cal = float(f.calories) * mult
        pro = float(f.protein_g) * mult
        carb = float(f.carbohydrates_g) * mult
        fat = float(f.fat_g) * mult

        total_cal += cal
        total_pro += pro
        total_carb += carb
        total_fat += fat

        items_out.append({
            "food_id": f.id,
            "food_name": f.food_name,
            "quantity": item.quantity,
            "serving_description": f.serving_description,
            "calories": round(cal, 1),
            "protein_g": round(pro, 1),
            "carbohydrates_g": round(carb, 1),
            "fat_g": round(fat, 1),
        })

    return {
        "id": t.id,
        "name": t.name,
        "meal_type": t.meal_type,
        "description": t.description,
        "suitable_for": t.suitable_for,
        "training_day_type": t.training_day_type,
        "total_calories": round(total_cal, 1),
        "total_protein_g": round(total_pro, 1),
        "total_carbohydrates_g": round(total_carb, 1),
        "total_fat_g": round(total_fat, 1),
        "items": items_out,
    }

@router.get("/meals/templates", response_model=list[MealTemplateOut])
def list_meal_templates(db: Session = Depends(get_db)):
    templates = db.scalars(
        select(MealTemplate).options(
            selectinload(MealTemplate.items).selectinload(MealTemplateItem.food)
        )
    ).all()
    return [serialize_template(t) for t in templates]

@router.get("/meals/templates/{template_id}", response_model=MealTemplateOut)
def get_meal_template(template_id: int, db: Session = Depends(get_db)):
    template = db.scalar(
        select(MealTemplate)
        .options(selectinload(MealTemplate.items).selectinload(MealTemplateItem.food))
        .where(MealTemplate.id == template_id)
    )
    if not template:
        raise HTTPException(status_code=404, detail="Meal template not found.")
    return serialize_template(template)

@router.post("/meals")
def log_meal(
    body: MealIn,
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    food_ids = [item.food_id for item in body.items]
    existing_foods = {
        f.id: f
        for f in db.scalars(select(Food).where(Food.id.in_(food_ids))).all()
    }
    if len(existing_foods) != len(set(food_ids)):
        raise HTTPException(status_code=422, detail="One or more selected food IDs do not exist.")

    log = MealLog(
        athlete_id=athlete.id,
        date=body.date,
        meal_type=body.meal_type,
        notes=body.notes,
    )
    db.add(log)
    db.flush()

    for item in body.items:
        db.add(
            MealLogItem(
                meal_log_id=log.id,
                food_id=item.food_id,
                quantity=item.quantity,
                serving_multiplier=item.serving_multiplier,
            )
        )

    db.commit()
    nutrition = calculate_daily_nutrition(db, athlete.id, body.date)
    return {
        "id": log.id,
        "date": str(body.date),
        "meal_type": body.meal_type,
        "nutrition": nutrition,
    }

@router.post("/meals/template/log")
def log_from_template(
    template_id: int,
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    template = db.scalar(
        select(MealTemplate)
        .options(selectinload(MealTemplate.items))
        .where(MealTemplate.id == template_id)
    )
    if not template:
        raise HTTPException(status_code=404, detail="Meal template not found.")

    log = MealLog(
        athlete_id=athlete.id,
        date=date.today(),
        meal_type=template.meal_type,
        notes=f"Logged from template: {template.name}",
    )
    db.add(log)
    db.flush()

    for item in template.items:
        db.add(
            MealLogItem(
                meal_log_id=log.id,
                food_id=item.food_id,
                quantity=item.quantity,
                serving_multiplier=item.serving_multiplier,
            )
        )

    db.commit()
    nutrition = calculate_daily_nutrition(db, athlete.id, date.today())
    return {
        "id": log.id,
        "template_name": template.name,
        "nutrition": nutrition,
    }

@router.get("/meals/today")
def get_today_meals(
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    logs = db.scalars(
        select(MealLog)
        .options(selectinload(MealLog.items).selectinload(MealLogItem.food))
        .where(MealLog.athlete_id == athlete.id, MealLog.date == date.today())
        .order_by(MealLog.created_at.asc())
    ).all()

    results = []
    for log in logs:
        cal = sum(float(i.food.calories) * float(i.quantity) * float(i.serving_multiplier) for i in log.items)
        results.append({
            "id": log.id,
            "meal_type": log.meal_type,
            "notes": log.notes,
            "calories": round(cal, 1),
            "items": [
                {
                    "food_id": i.food.id,
                    "food_name": i.food.food_name,
                    "serving_description": i.food.serving_description,
                    "quantity": i.quantity,
                    "calories": round(float(i.food.calories) * float(i.quantity) * float(i.serving_multiplier), 1),
                    "protein_g": round(float(i.food.protein_g) * float(i.quantity) * float(i.serving_multiplier), 1),
                    "carbohydrates_g": round(float(i.food.carbohydrates_g) * float(i.quantity) * float(i.serving_multiplier), 1),
                    "fat_g": round(float(i.food.fat_g) * float(i.quantity) * float(i.serving_multiplier), 1),
                }
                for i in log.items
            ],
        })
    return results

@router.get("/nutrition/today")
def get_nutrition_today(
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    return calculate_daily_nutrition(db, athlete.id, date.today())
