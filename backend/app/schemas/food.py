from pydantic import BaseModel

class FoodOut(BaseModel):
    id: int
    food_name: str
    category: str
    serving_description: str
    serving_quantity: float
    serving_unit: str

    calories: float
    protein_g: float
    carbohydrates_g: float
    fat_g: float
    fiber_g: float | None = None
    sugar_g: float | None = None

    calcium_mg: float | None = None
    iron_mg: float | None = None
    magnesium_mg: float | None = None
    potassium_mg: float | None = None
    sodium_mg: float | None = None
    zinc_mg: float | None = None

    vitamin_d_mcg: float | None = None
    vitamin_c_mg: float | None = None
    vitamin_b12_mcg: float | None = None
    folate_mcg: float | None = None

    cholesterol_mg: float | None = None
    saturated_fat_g: float | None = None
