# AthleteFit Local Backend

AthleteFit is a localhost-only fitness, nutrition, recovery and running-performance tracker. The browser UI calls FastAPI; FastAPI stores all athlete records in MySQL and returns deterministic calculations and rule-based recommendations. It uses no AI, wearables, cloud services, Docker, or browser localStorage as a data source.

## Architecture

`Browser → FastAPI at localhost:8000 → MySQL athletefit → calculation and rules layer → JSON dashboard response`

The current scope is manual tracking for running athletes. Nutrition comes from a predefined, versioned food dataset; meal logs send only food IDs and serving counts, so the client never supplies its own macro values.

## Local setup

1. Install and start MySQL 8 locally. Create the database and tables:

```powershell
& 'C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe' -u root -p < database\schema.sql
& 'C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe' -u root -p < database\seed_workouts.sql
```

2. Create `backend\.env` from `backend\.env.example`, replacing the password in `DATABASE_URL`. Never commit this file.

3. From `backend`, create a virtual environment and install the local API dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

4. Import the predefined food dataset and start FastAPI:

```powershell
python scripts\import_foods.py
uvicorn app.main:app --reload --port 8000
```

5. In another terminal at the repository root, serve the frontend:

```powershell
python -m http.server 4173
```

Open `http://localhost:4173`. The first launch creates a local `demo@athletefit.local` runner account with password `athletefit-demo`; use the auth API to create other local athletes.

FastAPI documentation is at `http://localhost:8000/docs`.

## Database and APIs

Core tables are `users`, `athletes`, `daily_checkins`, `foods`, `meal_templates`, `meal_template_items`, `meal_logs`, `meal_log_items`, `hydration`, `running_activities`, `running_workout_plans`, `performance`, `daily_metrics`, and `recommendations`.

Important endpoints: `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/checkins`, `GET /api/foods/search?q=oats`, `POST /api/meals`, `POST /api/running/activities`, `POST /api/hydration`, `GET /api/dashboard/today`, `GET /api/plan/today`, and `GET /api/analytics/overview`.

## Calculation and rule notes

- Training load = duration in minutes × RPE.
- Pace = duration ÷ distance; speed = distance ÷ duration. Both return null when distance is not supplied.
- Readiness and recovery weights live in `backend/app/calculations.py`; the backend is authoritative.
- Hydration uses body weight plus manually logged running duration and RPE.
- Safety rules return rest/recovery rather than an aggressive running plan when pain or very low readiness is present.
- Fatigue analysis returns `insufficient_data` until enough real check-ins exist; no historical data is invented.

Run unit tests with `pytest backend/tests` after activating the virtual environment.
