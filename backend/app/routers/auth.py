import hashlib
import secrets
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..database import get_db
from ..deps import current_athlete
from ..models.athlete import User, Athlete
from ..models.health import AthleteHealth
from ..schemas.auth import RegisterIn, LoginIn

router = APIRouter(prefix="/api/auth", tags=["auth"])

def hash_password(password: str) -> str:
    """Secure SHA-256 password hashing for local database."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

@router.post("/register")
def register(body: RegisterIn, db: Session = Depends(get_db)):
    email = body.email.lower().strip()
    if "@" not in email or "." not in email:
        raise HTTPException(status_code=422, detail="Invalid email format.")

    if body.confirm_password is not None and body.password != body.confirm_password:
        raise HTTPException(status_code=422, detail="Passwords do not match.")

    if len(body.password) < 6:
        raise HTTPException(status_code=422, detail="Password must be at least 6 characters.")

    existing = db.scalar(select(User).where(User.email == email))
    if existing:
        raise HTTPException(status_code=409, detail="Email is already registered.")

    token = secrets.token_urlsafe(32)
    user = User(email=email, password_hash=hash_password(body.password), token=token)
    db.add(user)
    db.flush()

    weight_val = body.weight_kg if body.weight_kg is not None else 70.0

    athlete = Athlete(
        user_id=user.id,
        name=body.name.strip(),
        age=body.age,
        gender=body.gender,
        height_cm=body.height_cm,
        weight_kg=weight_val,
        sport="Running",
        running_event=body.running_event,
        running_goal=body.running_goal or "endurance",
        dietary_preference=body.dietary_preference,
        allergies=body.allergies,
    )
    db.add(athlete)
    db.flush()

    # Pre-create empty AthleteHealth record
    health = AthleteHealth(
        athlete_id=athlete.id,
        is_profile_completed=False,
    )
    db.add(health)
    db.commit()

    return {
        "token": token,
        "is_profile_completed": False,
        "athlete": {
            "id": athlete.id,
            "name": athlete.name,
            "weight_kg": athlete.weight_kg,
            "sport": "Running",
            "running_goal": athlete.running_goal,
            "is_profile_completed": False,
        },
    }

@router.post("/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    email = body.email.lower().strip()
    user = db.scalar(select(User).where(User.email == email))
    if not user or user.password_hash != hash_password(body.password):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    user.token = secrets.token_urlsafe(32)
    db.commit()

    is_completed = False
    if user.athlete and user.athlete.health_profile:
        is_completed = user.athlete.health_profile.is_profile_completed

    return {
        "token": user.token,
        "is_profile_completed": is_completed,
        "athlete": {
            "id": user.athlete.id,
            "name": user.athlete.name,
            "weight_kg": user.athlete.weight_kg,
            "sport": "Running",
            "running_goal": user.athlete.running_goal,
            "is_profile_completed": is_completed,
        },
    }

@router.post("/logout")
def logout(
    authorization: Annotated[str | None, Header()] = None,
    db: Session = Depends(get_db),
):
    if authorization and authorization.startswith("Bearer "):
        token = authorization.removeprefix("Bearer ").strip()
        user = db.scalar(select(User).where(User.token == token))
        if user:
            user.token = None
            db.commit()
    return {"message": "Logged out successfully"}
