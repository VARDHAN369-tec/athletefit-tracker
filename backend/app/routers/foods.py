from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..database import get_db
from ..models.food import Food
from ..schemas.food import FoodOut

router = APIRouter(prefix="/api/foods", tags=["foods"])

def serialize_food(f: Food) -> dict:
    return {c.name: getattr(f, c.name) for c in f.__table__.columns}

@router.get("", response_model=list[FoodOut])
def list_foods(
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    foods = db.scalars(select(Food).order_by(Food.food_name.asc()).limit(limit)).all()
    return foods

@router.get("/search", response_model=list[FoodOut])
def search_foods(
    q: str = Query(min_length=1, max_length=80),
    db: Session = Depends(get_db),
):
    query_str = f"%{q.strip()}%"
    foods = db.scalars(
        select(Food)
        .where(Food.food_name.ilike(query_str) | Food.category.ilike(query_str))
        .order_by(Food.food_name.asc())
        .limit(20)
    ).all()
    return foods

@router.get("/{food_id}", response_model=FoodOut)
def get_food(food_id: int, db: Session = Depends(get_db)):
    food = db.get(Food, food_id)
    if not food:
        raise HTTPException(status_code=404, detail="Food item not found in predefined database.")
    return food
