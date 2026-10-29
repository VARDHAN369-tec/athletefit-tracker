import csv
import hashlib
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.orm import Session

from .database import Base, engine, get_db, SessionLocal
from .models.athlete import User, Athlete
from .models.food import Food
from .models.workout_plan import WorkoutPlan
from .models.meal import MealTemplate, MealTemplateItem
from .routers import all_routers

def hash_pw(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def ensure_seed_data():
    """Ensure demo user, verified foods, workout plans, and meal templates exist on startup."""
    db: Session = SessionLocal()
    try:
        # 1. Demo Runner Account
        demo_email = "demo@athletefit.local"
        demo_user = db.scalar(select(User).where(User.email == demo_email))
        if not demo_user:
            demo_user = User(
                email=demo_email,
                password_hash=hash_pw("athletefit-demo"),
                token="demo-runner-token-athletefit",
            )
            db.add(demo_user)
            db.flush()
            demo_athlete = Athlete(
                user_id=demo_user.id,
                name="Rohan Verma",
                age=26,
                gender="male",
                height_cm=178.0,
                weight_kg=70.0,
                sport="Running",
                running_event="10K",
                running_goal="endurance",
                dietary_preference="non-vegetarian",
                allergies="none",
            )
            db.add(demo_athlete)
            db.commit()

        # 2. Predefined Foods from CSV if table is empty
        food_count = db.scalar(select(Food.id).limit(1))
        if not food_count:
            csv_path = Path(__file__).resolve().parents[2] / "data" / "foods.csv"
            if csv_path.exists():
                with csv_path.open(newline="", encoding="utf-8") as f:
                    for row in csv.DictReader(f):
                        text_fields = {
                            "food_name": row["food_name"].strip(),
                            "category": row["category"].strip(),
                            "serving_description": row["serving_description"].strip(),
                            "serving_unit": row["serving_unit"].strip(),
                        }
                        numeric_fields = {
                            k: (float(row[k]) if row[k] and row[k].strip() != "" else None)
                            for k in row if k not in text_fields
                        }
                        db.add(Food(**text_fields, **numeric_fields))
                db.commit()

        # 3. Predefined Running Workout Plans if empty
        plan_count = db.scalar(select(WorkoutPlan.id).limit(1))
        if not plan_count:
            default_plans = [
                WorkoutPlan(
                    name="Easy aerobic base run",
                    workout_type="easy run",
                    goal="endurance",
                    difficulty="easy",
                    duration_minutes=45,
                    distance_km=6.0,
                    warmup="10 minutes easy dynamic mobility and slow jog",
                    main_workout="30 minutes conversational running at steady heart rate",
                    cooldown="5 minutes easy walk and calf/hamstring stretches",
                    target_rpe="3-5",
                    description="Steady aerobic base session to develop cardiovascular foundation without accumulating excessive fatigue.",
                ),
                WorkoutPlan(
                    name="Active recovery run",
                    workout_type="recovery run",
                    goal="recovery",
                    difficulty="easy",
                    duration_minutes=30,
                    distance_km=3.5,
                    warmup="5 minutes gentle walk and ankle rotations",
                    main_workout="20 minutes very easy jog (pure recovery zone)",
                    cooldown="5 minutes easy walk and gentle static stretching",
                    target_rpe="2-3",
                    description="Low-stress movement to promote blood circulation, flush metabolites, and facilitate active muscular recovery.",
                ),
                WorkoutPlan(
                    name="Controlled lactate tempo run",
                    workout_type="tempo run",
                    goal="performance improvement",
                    difficulty="moderate",
                    duration_minutes=50,
                    distance_km=8.0,
                    warmup="15 minutes easy warm-up jog with 3x60m strides",
                    main_workout="20 minutes controlled sustained tempo at comfortably hard pace",
                    cooldown="15 minutes easy cooldown jog",
                    target_rpe="6-8",
                    description="Sustained threshold effort designed to raise lactate threshold and improve sustained race-pace efficiency.",
                ),
                WorkoutPlan(
                    name="VO2 max interval session",
                    workout_type="interval run",
                    goal="speed",
                    difficulty="hard",
                    duration_minutes=55,
                    distance_km=8.5,
                    warmup="15 minutes easy jog with dynamic drills and 4x80m strides",
                    main_workout="5 x 800m repeats at 5K race pace with 2 minutes standing/walking recovery",
                    cooldown="10 minutes easy cooldown jog and mobility",
                    target_rpe="7-9",
                    description="High-intensity aerobic intervals designed to maximize aerobic power, VO2 max, and running economy.",
                ),
                WorkoutPlan(
                    name="Aerobic endurance long run",
                    workout_type="long run",
                    goal="endurance",
                    difficulty="moderate",
                    duration_minutes=75,
                    distance_km=12.5,
                    warmup="10 minutes progressive easy warm-up",
                    main_workout="60 minutes sustained aerobic running at conversational pace",
                    cooldown="5 minutes easy walking cool-down",
                    target_rpe="4-6",
                    description="Long aerobic volume session to train lipid metabolism, muscular resilience, and mental endurance for distance events.",
                ),
                WorkoutPlan(
                    name="Hill repeat power session",
                    workout_type="hill run",
                    goal="strength",
                    difficulty="hard",
                    duration_minutes=45,
                    distance_km=6.0,
                    warmup="15 minutes easy jog followed by dynamic mobility drills",
                    main_workout="8 x 45-second uphill sprint efforts with easy jog-down recovery",
                    cooldown="10 minutes flat easy cooldown jog",
                    target_rpe="7-8",
                    description="Uphill running intervals to build explosive hip drive, calf/quad strength, and improved stride mechanics.",
                ),
                WorkoutPlan(
                    name="Short sprint and neuromuscular session",
                    workout_type="speed session",
                    goal="speed",
                    difficulty="hard",
                    duration_minutes=40,
                    distance_km=5.0,
                    warmup="15 minutes comprehensive warm-up, A-skips, B-skips, high knees",
                    main_workout="6 x 100m flying sprints at 95% effort with 3 minutes full recovery",
                    cooldown="10 minutes easy jog and mobility",
                    target_rpe="8-9",
                    description="Pure neuromuscular recruitment and top-end speed training with full recovery between repetitions.",
                ),
                WorkoutPlan(
                    name="5K / 10K time trial benchmark",
                    workout_type="time trial",
                    goal="performance improvement",
                    difficulty="hard",
                    duration_minutes=50,
                    distance_km=7.5,
                    warmup="15 minutes progressive warm-up with 4 accelerating strides",
                    main_workout="5.0 km maximal continuous effort for fitness benchmarking",
                    cooldown="10 minutes slow walking and cooldown jog",
                    target_rpe="9-10",
                    description="Benchmark fitness assessment to evaluate current race fitness and establish calibrated training paces.",
                ),
                WorkoutPlan(
                    name="Race taper preparation run",
                    workout_type="race preparation",
                    goal="race preparation",
                    difficulty="moderate",
                    duration_minutes=35,
                    distance_km=5.0,
                    warmup="10 minutes very easy jog",
                    main_workout="15 minutes light aerobic running with 3 x 45-second race-pace surges",
                    cooldown="10 minutes gentle cooldown and hydration focus",
                    target_rpe="4-5",
                    description="Sharpening run during race taper week to maintain neuromuscular cadence while storing glycogen and resting legs.",
                ),
                WorkoutPlan(
                    name="Rest, mobility and tissue restoration",
                    workout_type="rest/recovery",
                    goal="recovery",
                    difficulty="easy",
                    duration_minutes=20,
                    distance_km=None,
                    warmup="5 minutes light breathing exercises and spinal mobility",
                    main_workout="15 minutes gentle foam rolling, hip mobility, and hamstring release",
                    cooldown="5 minutes deep diaphragmatic breathing",
                    target_rpe="1-2",
                    description="Complete non-impact recovery day. Facilitates parasympathetic activation and tissue repair. Not medical advice.",
                ),
            ]
            db.add_all(default_plans)
            db.commit()

    finally:
        db.close()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize database tables on startup
    Base.metadata.create_all(engine)
    ensure_seed_data()
    yield

app = FastAPI(
    title="AthleteFit Local API",
    version="1.0.0",
    description="AthleteFit is a local running athlete performance, recovery and nutrition platform. Operates on deterministic calculations, predefined foods, and rule-based guidance. Strictly no AI.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in all_routers:
    app.include_router(router)

@app.get("/health", tags=["system"])
def health_check(db: Session = Depends(get_db)):
    db.execute(select(1))
    return {"status": "ok", "database": "mysql", "sport": "Running"}

frontend_dir = Path(__file__).resolve().parents[2]
if (frontend_dir / "index.html").exists():
    from fastapi.staticfiles import StaticFiles
    app.mount("/", StaticFiles(directory=str(frontend_dir), html=True), name="frontend")
