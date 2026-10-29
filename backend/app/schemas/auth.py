from pydantic import BaseModel, Field

class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=3, max_length=255, description="Athlete email address")
    password: str = Field(min_length=6, description="Minimum 6 characters")
    confirm_password: str | None = None
    terms_accepted: bool = True
    privacy_accepted: bool = True
    # Optional legacy registration fields (kept for backward compatibility with existing tests)
    weight_kg: float | None = Field(default=70.0, gt=20.0, le=300.0)
    age: int | None = Field(default=None, ge=10, le=110)
    gender: str | None = None
    height_cm: float | None = Field(default=None, ge=50.0, le=260.0)
    running_event: str | None = None
    running_goal: str | None = "endurance"
    dietary_preference: str | None = None
    allergies: str | None = None

class LoginIn(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str

class TokenResponse(BaseModel):
    token: str
    athlete: dict
