from typing import Annotated
from fastapi import Depends, HTTPException, Header
from sqlalchemy import select
from sqlalchemy.orm import Session
from .database import get_db
from .models.athlete import User, Athlete

def current_athlete(
    authorization: Annotated[str | None, Header()] = None,
    db: Session = Depends(get_db),
) -> Athlete:
    """Extract authenticated athlete from Bearer token."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Bearer token required. Please log in.")
    token = authorization.removeprefix("Bearer ").strip()
    user = db.scalar(select(User).where(User.token == token))
    if not user or not user.athlete:
        raise HTTPException(status_code=401, detail="Invalid or expired local session.")
    return user.athlete
