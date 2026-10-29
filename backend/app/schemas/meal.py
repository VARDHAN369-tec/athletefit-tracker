import datetime
from pydantic import BaseModel, Field

class MealItemIn(BaseModel):
    food_id: int
    quantity: float = Field(default=1.0, gt=0.0, le=20.0)
    serving_multiplier: float = Field(default=1.0, gt=0.0, le=20.0)

class MealIn(BaseModel):
    date: datetime.date = Field(default_factory=datetime.date.today)
    meal_type: str = Field(min_length=2, max_length=60)
    notes: str | None = None
    items: list[MealItemIn] = Field(min_length=1)

class MealTemplateItemOut(BaseModel):
    food_id: int
    food_name: str
    quantity: float
    serving_description: str
    calories: float
    protein_g: float
    carbohydrates_g: float
    fat_g: float

class MealTemplateOut(BaseModel):
    id: int
    name: str
    meal_type: str
    description: str | None = None
    suitable_for: str | None = None
    training_day_type: str | None = None
    total_calories: float
    total_protein_g: float
    total_carbohydrates_g: float
    total_fat_g: float
    items: list[MealTemplateItemOut]
