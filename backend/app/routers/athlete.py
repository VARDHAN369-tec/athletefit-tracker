from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..database import get_db
from ..deps import current_athlete
from ..models.athlete import Athlete
from ..schemas.athlete import AthleteUpdateIn, AthleteOut

router = APIRouter(prefix="/api/athlete", tags=["athlete"])

@router.get("/me", response_model=AthleteOut)
def get_me(athlete: Athlete = Depends(current_athlete)):
    return athlete

@router.put("/me", response_model=AthleteOut)
def update_me(
    body: AthleteUpdateIn,
    athlete: Athlete = Depends(current_athlete),
    db: Session = Depends(get_db),
):
    updates = body.model_dump(exclude_unset=True)
    for key, val in updates.items():
        if val is not None:
            setattr(athlete, key, val)
    db.commit()
    db.refresh(athlete)
    return athlete
