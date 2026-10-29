from pydantic import BaseModel, Field

class WaterIn(BaseModel):
    amount_ml: float = Field(gt=0.0, le=10000.0, description="Milliliters of water logged")

class HydrationOut(BaseModel):
    consumed_ml: float
    target_ml: float
    remaining_ml: float
    percentage: float
