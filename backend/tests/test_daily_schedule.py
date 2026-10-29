import pytest
from datetime import date, timedelta
from fastapi.testclient import TestClient
from sqlalchemy import select, delete
from app.main import app
from app.database import SessionLocal
from app.models.athlete import Athlete
from app.models.checkin import DailyCheckin
from app.models.running import RunningActivity
from app.models.daily_schedule import DailyPlan, ScheduledEvent

@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c

@pytest.fixture(scope="module")
def auth_headers(client):
    res = client.post("/api/auth/login", json={"email": "demo@athletefit.local", "password": "athletefit-demo"})
    assert res.status_code == 200
    token = res.json()["token"]
    return {"Authorization": f"Bearer {token}"}

# TEST CASE 1: Healthy athlete with good readiness (>= 75)
def test_case_1_healthy_athlete_good_readiness(client, auth_headers):
    # Set athlete profile
    with SessionLocal() as db:
        athlete = db.scalar(select(Athlete).limit(1))
        athlete.running_goal = "endurance"
        athlete.dietary_preference = "non-vegetarian"
        athlete.allergies = "none"
        db.commit()

    checkin_payload = {
        "mood": 5, "sleep_hours": 8.5, "sleep_quality": 9, "recovery": 4,
        "energy": 9, "motivation": 8, "stress": 1, "soreness": 1, "fatigue": 1,
        "pain": 0, "injury": False, "rest_requirement": 0
    }
    client.post("/api/checkins", json=checkin_payload, headers=auth_headers)

    res = client.post("/api/plans/generate", json={"force_replace": True}, headers=auth_headers)
    assert res.status_code == 200
    plan = res.json()

    assert plan["status"] == "generated"
    assert plan["readiness_score"] >= 75
    assert len(plan["events"]) >= 5
    workout_ev = next(e for e in plan["events"] if e["event_type"] == "workout")
    assert workout_ev["workout"]["workout_type"] in ["long run", "easy run", "tempo run"]
    assert "rest" not in workout_ev["workout"]["workout_type"]

# TEST CASE 2: Athlete with low readiness (< 40)
def test_case_2_athlete_low_readiness(client, auth_headers):
    checkin_payload = {
        "mood": 1, "sleep_hours": 4.0, "sleep_quality": 2, "recovery": 1,
        "energy": 2, "motivation": 2, "stress": 9, "soreness": 6, "fatigue": 9,
        "pain": 0, "injury": False, "rest_requirement": 3
    }
    c_res = client.post("/api/checkins", json=checkin_payload, headers=auth_headers)
    assert c_res.status_code == 200

    res = client.post("/api/plans/generate", json={"force_replace": True}, headers=auth_headers)
    assert res.status_code == 200
    plan = res.json()

    assert plan["readiness_score"] < 40
    workout_ev = next(e for e in plan["events"] if e["event_type"] == "workout")
    assert workout_ev["workout"]["workout_type"] in ["rest/recovery", "recovery run"]

# TEST CASE 3: Athlete with significant pain / injury
def test_case_3_athlete_significant_pain(client, auth_headers):
    checkin_payload = {
        "mood": 3, "sleep_hours": 7.0, "sleep_quality": 6, "recovery": 2,
        "energy": 6, "motivation": 5, "stress": 4, "soreness": 5, "fatigue": 3,
        "pain": 2, "injury": True, "rest_requirement": 3
    }
    c_res = client.post("/api/checkins", json=checkin_payload, headers=auth_headers)
    assert c_res.status_code == 200

    res = client.post("/api/plans/generate", json={"force_replace": True}, headers=auth_headers)
    assert res.status_code == 200
    plan = res.json()

    workout_ev = next(e for e in plan["events"] if e["event_type"] == "workout")
    assert workout_ev["workout"]["workout_type"] == "rest/recovery"
    assert "contraindicated" in workout_ev["reason"] or "pain" in workout_ev["reason"].lower()
    assert any("Safety Alert" in w for w in plan["warnings"])

# TEST CASE 4: Athlete with high recent training load
def test_case_4_athlete_high_training_load(client, auth_headers):
    today = date.today()
    with SessionLocal() as db:
        athlete = db.scalar(select(Athlete).limit(1))
        for i in range(1, 4):
            db.add(RunningActivity(
                athlete_id=athlete.id,
                date=today - timedelta(days=i),
                duration_minutes=60,
                rpe=8,
                distance_km=10.0,
                workout_type="interval run"
            ))
        db.commit()

    checkin_payload = {
        "mood": 4, "sleep_hours": 7.5, "sleep_quality": 7, "recovery": 3,
        "energy": 7, "motivation": 6, "stress": 3, "soreness": 4, "fatigue": 4,
        "pain": 0, "injury": False, "rest_requirement": 1
    }
    client.post("/api/checkins", json=checkin_payload, headers=auth_headers)

    res = client.post("/api/plans/generate", json={"force_replace": True}, headers=auth_headers)
    assert res.status_code == 200
    plan = res.json()

    workout_ev = next(e for e in plan["events"] if e["event_type"] == "workout")
    assert workout_ev["workout"]["workout_type"] in ["easy run", "recovery run"]

# TEST CASE 5: Athlete preparing for a 5K (sufficiently recovered)
def test_case_5_athlete_preparing_for_5k(client, auth_headers):
    today = date.today()
    with SessionLocal() as db:
        athlete = db.scalar(select(Athlete).limit(1))
        athlete.running_goal = "prepare for a 5K"
        athlete.running_event = "5K"
        # Clear recent hard sessions so recovered quality session can be scheduled
        db.execute(delete(RunningActivity).where(RunningActivity.athlete_id == athlete.id, RunningActivity.date >= today - timedelta(days=3)))
        db.commit()

    checkin_payload = {
        "mood": 5, "sleep_hours": 8.5, "sleep_quality": 9, "recovery": 4,
        "energy": 9, "motivation": 8, "stress": 1, "soreness": 1, "fatigue": 1,
        "pain": 0, "injury": False, "rest_requirement": 0
    }
    client.post("/api/checkins", json=checkin_payload, headers=auth_headers)

    res = client.post("/api/plans/generate", json={"force_replace": True}, headers=auth_headers)
    assert res.status_code == 200
    plan = res.json()

    workout_ev = next(e for e in plan["events"] if e["event_type"] == "workout")
    assert workout_ev["workout"]["workout_type"] in ["interval run", "time trial", "tempo run"]

# TEST CASE 6: Athlete preparing for a marathon
def test_case_6_athlete_preparing_for_marathon(client, auth_headers):
    today = date.today()
    with SessionLocal() as db:
        athlete = db.scalar(select(Athlete).limit(1))
        athlete.running_goal = "prepare for a marathon"
        athlete.running_event = "Marathon"
        db.execute(delete(RunningActivity).where(RunningActivity.athlete_id == athlete.id, RunningActivity.date >= today - timedelta(days=3)))
        db.commit()

    checkin_payload = {
        "mood": 5, "sleep_hours": 8.5, "sleep_quality": 9, "recovery": 4,
        "energy": 9, "motivation": 8, "stress": 1, "soreness": 1, "fatigue": 1,
        "pain": 0, "injury": False, "rest_requirement": 0
    }
    client.post("/api/checkins", json=checkin_payload, headers=auth_headers)

    res = client.post("/api/plans/generate", json={"force_replace": True}, headers=auth_headers)
    assert res.status_code == 200
    plan = res.json()

    workout_ev = next(e for e in plan["events"] if e["event_type"] == "workout")
    assert workout_ev["workout"]["workout_type"] in ["long run", "easy run", "tempo run"]

# TEST CASE 7: Vegetarian athlete
def test_case_7_vegetarian_athlete(client, auth_headers):
    with SessionLocal() as db:
        athlete = db.scalar(select(Athlete).limit(1))
        athlete.dietary_preference = "vegetarian"
        athlete.allergies = "none"
        db.commit()

    res = client.post("/api/plans/generate", json={"force_replace": True}, headers=auth_headers)
    assert res.status_code == 200
    plan = res.json()

    meal_events = [e for e in plan["events"] if e["event_type"] == "meal"]
    for me in meal_events:
        for it in me["meal"]["items"]:
            name = it["food_name"].lower()
            assert "chicken" not in name
            assert "fish" not in name
            assert "salmon" not in name

# TEST CASE 8: Athlete with food allergies (dairy, nuts)
def test_case_8_athlete_with_allergies(client, auth_headers):
    with SessionLocal() as db:
        athlete = db.scalar(select(Athlete).limit(1))
        athlete.dietary_preference = "non-vegetarian"
        athlete.allergies = "dairy, nuts"
        db.commit()

    res = client.post("/api/plans/generate", json={"force_replace": True}, headers=auth_headers)
    assert res.status_code == 200
    plan = res.json()

    meal_events = [e for e in plan["events"] if e["event_type"] == "meal"]
    for me in meal_events:
        for it in me["meal"]["items"]:
            name = it["food_name"].lower()
            assert "curd" not in name
            assert "milk" not in name
            assert "paneer" not in name
            assert "yogurt" not in name
            assert "almond" not in name
            assert "peanut" not in name

# TEST CASE 9: Athlete with insufficient food database coverage (severe allergies)
def test_case_9_insufficient_food_coverage(client, auth_headers):
    with SessionLocal() as db:
        athlete = db.scalar(select(Athlete).limit(1))
        athlete.dietary_preference = "vegan"
        athlete.allergies = "gluten, soy, nuts, dairy"
        db.commit()

    res = client.post("/api/plans/generate", json={"force_replace": True}, headers=auth_headers)
    assert res.status_code == 200
    plan = res.json()

    assert len(plan["warnings"]) > 0
    assert any("limited" in w.lower() or "coverage" in w.lower() or "target" in w.lower() for w in plan["warnings"])

# TEST CASE 10: Athlete with missing historical data (provisional plan)
def test_case_10_missing_historical_data(client, auth_headers):
    future_date = (date.today() + timedelta(days=25)).isoformat()
    res = client.post("/api/plans/generate", json={"date": future_date, "force_replace": True}, headers=auth_headers)
    assert res.status_code == 200
    plan = res.json()

    assert plan["status"] == "provisional"
    assert any("Provisional" in w for w in plan["warnings"])
    assert len(plan["events"]) >= 4

# TEST CASE 11: Athlete who skips breakfast
def test_case_11_athlete_skips_breakfast(client, auth_headers):
    today = date.today().isoformat()
    res = client.get("/api/plans/today", headers=auth_headers)
    plan = res.json()

    breakfast_ev = next(e for e in plan["events"] if e["event_type"] == "meal" and "breakfast" in e["title"].lower())
    patch_res = client.patch(f"/api/plans/events/{breakfast_ev['id']}", json={"status": "skipped"}, headers=auth_headers)
    assert patch_res.status_code == 200

    prog = client.get(f"/api/plans/{today}/progress", headers=auth_headers).json()
    assert prog["skipped_count"] >= 1
    assert any(e["id"] == breakfast_ev["id"] for e in prog["skipped_events"])

# TEST CASE 12: Athlete who completes a workout
def test_case_12_athlete_completes_workout(client, auth_headers):
    res = client.get("/api/plans/today", headers=auth_headers)
    plan = res.json()

    workout_ev = next(e for e in plan["events"] if e["event_type"] == "workout")
    comp_payload = {
        "actual_duration": 48.0,
        "actual_distance": 7.2,
        "actual_rpe": 6,
        "notes": "Felt smooth and controlled"
    }
    complete_res = client.post(f"/api/plans/events/{workout_ev['id']}/complete", json=comp_payload, headers=auth_headers)
    assert complete_res.status_code == 200

    # Verify through activities API
    act_res = client.get("/api/running/activities", headers=auth_headers)
    assert act_res.status_code == 200
    activities = act_res.json()
    assert any(a["duration_minutes"] == 48.0 for a in activities)

# TEST CASE 13: Athlete who skips a planned workout
def test_case_13_athlete_skips_planned_workout(client, auth_headers):
    today = date.today().isoformat()
    res = client.get("/api/plans/today", headers=auth_headers)
    plan = res.json()

    workout_ev = next(e for e in plan["events"] if e["event_type"] == "workout")
    skip_res = client.patch(f"/api/plans/events/{workout_ev['id']}", json={"status": "skipped"}, headers=auth_headers)
    assert skip_res.status_code == 200

    prog = client.get(f"/api/plans/{today}/progress", headers=auth_headers).json()
    assert any(e["id"] == workout_ev["id"] for e in prog["skipped_events"])

# TEST CASE 14: Athlete who consumes different quantities from the plan
def test_case_14_athlete_different_quantities(client, auth_headers):
    today = date.today().isoformat()
    res = client.get("/api/plans/today", headers=auth_headers)
    plan = res.json()

    lunch_ev = next(e for e in plan["events"] if e["event_type"] == "meal" and "lunch" in e["title"].lower())
    comp_payload = {
        "actual_calories": 850.0,
        "actual_protein": 42.0,
        "actual_carbohydrates": 110.0,
        "actual_fat": 22.0,
        "notes": "Added extra portion of rice and chicken"
    }
    complete_res = client.post(f"/api/plans/events/{lunch_ev['id']}/complete", json=comp_payload, headers=auth_headers)
    assert complete_res.status_code == 200

    nut_comp = client.get(f"/api/plans/{today}/nutrition", headers=auth_headers).json()
    assert nut_comp["consumed"]["calories"] >= 850.0

# TEST CASE 15: Athlete who changes workout time
def test_case_15_athlete_changes_workout_time(client, auth_headers):
    today = date.today().isoformat()
    res = client.get("/api/plans/today", headers=auth_headers)
    plan = res.json()

    workout_ev = next(e for e in plan["events"] if e["event_type"] == "workout")
    patch_res = client.patch(
        f"/api/plans/events/{workout_ev['id']}",
        json={"start_time": "18:00", "end_time": "18:45"},
        headers=auth_headers
    )
    assert patch_res.status_code == 200

    updated_plan = client.get(f"/api/plans/{today}", headers=auth_headers).json()
    updated_ev = next(e for e in updated_plan["events"] if e["id"] == workout_ev["id"])
    assert updated_ev["start_time"] == "18:00"
    assert updated_ev["end_time"] == "18:45"

# TEST CASE 16: Safe Regeneration Preserves Completed Events
def test_case_16_regeneration_preserves_completed_events(client, auth_headers):
    # Ensure fresh plan
    gen_res = client.post("/api/plans/generate", json={"force_replace": True}, headers=auth_headers)
    plan = gen_res.json()

    # Complete a meal event
    meal_ev = next(e for e in plan["events"] if e["event_type"] == "meal")
    client.post(
        f"/api/plans/events/{meal_ev['id']}/complete",
        json={"actual_calories": 520.0, "notes": "Completed before regen"},
        headers=auth_headers
    )

    # Regenerate remaining plan
    regen_res = client.post("/api/plans/regenerate", json={}, headers=auth_headers)
    assert regen_res.status_code == 200
    regen_data = regen_res.json()

    # Verify the completed event still exists and is marked completed
    found_completed = [e for e in regen_data["events"] if e["id"] == meal_ev["id"] or (e["title"] == meal_ev["title"] and e["status"] == "completed")]
    assert len(found_completed) > 0
    assert found_completed[0]["status"] == "completed"
