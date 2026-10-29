from app.calculations.readiness import calculate_readiness, readiness_category
from app.calculations.recovery import calculate_recovery, recovery_category
from app.calculations.hydration import calculate_hydration_target_ml, calculate_hydration_status
from app.calculations.running import calculate_pace, calculate_speed, calculate_training_load, running_metrics
from app.calculations.fatigue import calculate_fatigue_risk
from app.calculations.nutrition import calculate_bmr

def test_readiness_bounds_and_formula():
    res = calculate_readiness({
        "sleep_hours": 7.5,
        "sleep_quality": 8,
        "energy": 8,
        "recovery": 3,
        "mood": 5,
        "stress": 2,
        "soreness": 3,
        "pain": 0,
        "rest_requirement": 0,
    })
    assert 0 <= res["score"] <= 100
    assert res["category"] in ["Excellent", "Good", "Moderate", "Low", "Very Low"]
    assert res["score"] == 82
    assert res["category"] == "Good"

def test_readiness_zero_values():
    empty_res = calculate_readiness({})
    assert empty_res["score"] == 0
    assert empty_res["category"] == "Very Low"

def test_recovery_bounds():
    rec = calculate_recovery({
        "sleep_quality": 9,
        "sleep_hours": 8,
        "recovery": 4,
        "soreness": 1,
        "stress": 1,
        "fatigue": 0,
    })
    assert 0 <= rec["score"] <= 100
    assert rec["category"] in ["Excellent", "Good", "Moderate", "Low", "Very Low"]

def test_hydration_formula():
    base_ml = calculate_hydration_target_ml(70.0, 0, 0)
    assert base_ml >= 2450
    run_ml = calculate_hydration_target_ml(70.0, 60.0, 7.0)
    assert run_ml > base_ml

    status = calculate_hydration_status(1500, 3000)
    assert status["percentage"] == 50.0
    assert status["remaining_ml"] == 1500.0
    assert status["status"] == "Needs attention"

def test_running_pace_and_speed():
    # 45 minutes for 9 km -> 5 min/km, 12 km/h
    assert calculate_pace(45.0, 9.0) == 5.0
    assert calculate_speed(45.0, 9.0) == 12.0
    assert calculate_pace(45.0, 0) is None
    assert calculate_speed(0, 9.0) is None
    assert calculate_training_load(45.0, 7) == 315.0

def test_fatigue_risk_insufficient_data():
    res = calculate_fatigue_risk([], [])
    assert res["status"] == "insufficient_data"
    assert res["risk"] is None
    assert len(res["reasons"]) > 0

def test_bmr_formula():
    male_bmr = calculate_bmr(70.0, 175.0, 25, "male")
    assert male_bmr > 1500
