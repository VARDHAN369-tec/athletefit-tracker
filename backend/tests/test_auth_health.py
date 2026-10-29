import pytest
from fastapi.testclient import TestClient
from app.main import app

@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c

def test_auth_workflow_and_health_profile(client):
    # 1. Registration - Validation checks
    import time
    test_email = f"jane_{int(time.time())}@runner.test"

    # Mismatch passwords
    bad_res = client.post("/api/auth/register", json={
        "name": "Jane Runner",
        "email": test_email,
        "password": "SecretPass123",
        "confirm_password": "WrongPassword",
        "terms_accepted": True,
        "privacy_accepted": True,
    })
    assert bad_res.status_code == 422
    assert "Passwords do not match" in bad_res.json()["detail"]

    # Short password
    bad_res2 = client.post("/api/auth/register", json={
        "name": "Jane Runner",
        "email": test_email,
        "password": "123",
        "confirm_password": "123",
        "terms_accepted": True,
        "privacy_accepted": True,
    })
    assert bad_res2.status_code == 422

    # Successful registration
    reg_res = client.post("/api/auth/register", json={
        "name": "Jane Runner",
        "email": test_email,
        "password": "StrongPassword123!",
        "confirm_password": "StrongPassword123!",
        "terms_accepted": True,
        "privacy_accepted": True,
    })
    assert reg_res.status_code == 200
    reg_data = reg_res.json()
    assert "token" in reg_data
    assert reg_data["is_profile_completed"] is False
    jane_token = reg_data["token"]
    jane_headers = {"Authorization": f"Bearer {jane_token}"}

    # Duplicate registration prevented
    dup_res = client.post("/api/auth/register", json={
        "name": "Jane Runner Dup",
        "email": test_email,
        "password": "StrongPassword123!",
        "confirm_password": "StrongPassword123!",
    })
    assert dup_res.status_code == 409

    # 2. Login verification
    # Invalid password
    bad_login = client.post("/api/auth/login", json={
        "email": test_email,
        "password": "WrongPassword!",
    })
    assert bad_login.status_code == 401

    # Successful login
    login_res = client.post("/api/auth/login", json={
        "email": test_email,
        "password": "StrongPassword123!",
    })
    assert login_res.status_code == 200
    login_data = login_res.json()
    assert login_data["is_profile_completed"] is False
    jane_token = login_data["token"]
    jane_headers = {"Authorization": f"Bearer {jane_token}"}

    # 3. Health Profile Unauthenticated Access Prevention
    unauth_res = client.get("/api/health/profile")
    assert unauth_res.status_code == 401

    # 4. Multi-section Health Setup for Jane
    setup_payload = {
        "name": "Jane Runner",
        "date_of_birth": "1998-05-14",
        "age": 28,
        "gender": "female",
        "height_cm": 168.0,
        "weight_kg": 58.5,
        "sport": "Running",
        "playing_position": "Distance Runner",
        "running_event": "Half Marathon",
        "training_experience": "advanced",
        "training_level": "competitive",

        # Optional body composition
        "body_fat_percentage": 19.5,
        "lean_body_mass_kg": 47.1,
        "waist_circumference_cm": 68.0,

        # Medical & health with injury/restriction
        "existing_injuries": "Mild achilles tightness",
        "injury_affected_area": "Right lower calf/achilles",
        "injury_status": "recovering",
        "exercise_restrictions": "Avoid steep downhill sprints",
        "has_activity_restrictions": True,
        "medical_conditions": "None reported",
        "medications": "None",

        # Sleep baseline
        "baseline_sleep_hours": 8.0,
        "baseline_sleep_quality": 8,
        "baseline_recovery_level": 3,
        "baseline_fatigue_level": 3,
        "baseline_muscle_soreness": 2,
        "baseline_stress_level": 3,

        # Fitness goals
        "fitness_goals": ["improve_endurance", "improve_competition_performance"],
        "fitness_goal_details": "Sub 1:40 half marathon target",

        # Dietary
        "dietary_preference": "vegetarian",
        "food_allergies": "Peanuts",
        "food_intolerances": "Lactose",
        "dietary_restrictions": "Gluten-light",
        "avoid_foods": "Fried foods before racing",

        # Consent
        "consent_health_data": True,
        "consent_fitness_tracking": True,
    }

    setup_res = client.post("/api/health/setup", json=setup_payload, headers=jane_headers)
    assert setup_res.status_code == 200
    hp = setup_res.json()
    assert hp["is_profile_completed"] is True
    assert hp["calculated_bmi"] is not None
    assert hp["calculated_bmi_category"] == "Normal weight"
    assert hp["calculated_bmr_estimate"] is not None
    assert hp["dietary_preference"] == "vegetarian"
    assert hp["food_allergies"] == "Peanuts"
    assert len(hp["consents"]) == 2

    # Verify status on subsequent login
    login_res2 = client.post("/api/auth/login", json={
        "email": test_email,
        "password": "StrongPassword123!",
    })
    assert login_res2.status_code == 200
    assert login_res2.json()["is_profile_completed"] is True
    jane_token = login_res2.json()["token"]
    jane_headers = {"Authorization": f"Bearer {jane_token}"}

    # 5. Section-by-Section Editing
    # Edit Basic Info
    basic_edit = client.put("/api/health/sections/basic", json={
        "name": "Jane R. Runner",
        "weight_kg": 59.0,
        "height_cm": 168.0,
        "training_level": "elite",
    }, headers=jane_headers)
    assert basic_edit.status_code == 200
    assert basic_edit.json()["name"] == "Jane R. Runner"
    assert basic_edit.json()["weight_kg"] == 59.0
    assert basic_edit.json()["training_level"] == "elite"
    # Verify other fields weren't overwritten
    assert basic_edit.json()["food_allergies"] == "Peanuts"

    # Edit Dietary
    diet_edit = client.put("/api/health/sections/dietary", json={
        "dietary_preference": "vegan",
        "food_allergies": "Peanuts and Tree Nuts",
        "food_intolerances": "Lactose",
    }, headers=jane_headers)
    assert diet_edit.status_code == 200
    assert diet_edit.json()["dietary_preference"] == "vegan"
    assert diet_edit.json()["food_allergies"] == "Peanuts and Tree Nuts"

    # 6. Privacy & Consent Withdrawal
    withdraw_res = client.post("/api/health/consent/withdraw", headers=jane_headers)
    assert withdraw_res.status_code == 200
    withdrawn_consents = [c for c in withdraw_res.json()["consents"] if c["consent_purpose"] == "health_data_processing"]
    assert len(withdrawn_consents) > 0
    assert withdrawn_consents[0]["status"] == "withdrawn"

    # 7. Multi-tenant isolation test: Demo user cannot see Jane's records through auth
    demo_login = client.post("/api/auth/login", json={"email": "demo@athletefit.local", "password": "athletefit-demo"})
    demo_headers = {"Authorization": f"Bearer {demo_login.json()['token']}"}
    demo_hp = client.get("/api/health/profile", headers=demo_headers).json()
    assert demo_hp["name"] != "Jane R. Runner"
    assert demo_hp["athlete_id"] != hp["athlete_id"]

    # 8. Logout
    logout_res = client.post("/api/auth/logout", headers=jane_headers)
    assert logout_res.status_code == 200

    # Old token invalidated
    revoked_check = client.get("/api/health/profile", headers=jane_headers)
    assert revoked_check.status_code == 401
