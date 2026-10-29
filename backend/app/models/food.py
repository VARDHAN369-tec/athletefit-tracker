from sqlalchemy import Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from ..database import Base

class Food(Base):
    __tablename__ = "foods"

    id: Mapped[int] = mapped_column(primary_key=True)
    food_name: Mapped[str] = mapped_column(String(160), index=True)
    category: Mapped[str] = mapped_column(String(80), index=True)
    serving_description: Mapped[str] = mapped_column(String(120))
    serving_quantity: Mapped[float] = mapped_column(Float)
    serving_unit: Mapped[str] = mapped_column(String(30))

    # Macronutrients
    calories: Mapped[float] = mapped_column(Float)
    protein_g: Mapped[float] = mapped_column(Float)
    carbohydrates_g: Mapped[float] = mapped_column(Float)
    fat_g: Mapped[float] = mapped_column(Float)
    fiber_g: Mapped[float | None] = mapped_column(Float, nullable=True)
    sugar_g: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Minerals
    calcium_mg: Mapped[float | None] = mapped_column(Float, nullable=True)
    iron_mg: Mapped[float | None] = mapped_column(Float, nullable=True)
    magnesium_mg: Mapped[float | None] = mapped_column(Float, nullable=True)
    potassium_mg: Mapped[float | None] = mapped_column(Float, nullable=True)
    sodium_mg: Mapped[float | None] = mapped_column(Float, nullable=True)
    zinc_mg: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Vitamins
    vitamin_d_mcg: Mapped[float | None] = mapped_column(Float, nullable=True)
    vitamin_c_mg: Mapped[float | None] = mapped_column(Float, nullable=True)
    vitamin_b12_mcg: Mapped[float | None] = mapped_column(Float, nullable=True)
    folate_mcg: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Other
    cholesterol_mg: Mapped[float | None] = mapped_column(Float, nullable=True)
    saturated_fat_g: Mapped[float | None] = mapped_column(Float, nullable=True)
