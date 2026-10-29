import pytest
from fastapi.testclient import TestClient
from app.main import app

@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c

def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["database"] == "mysql"
    assert data["sport"] == "Running"

def test_login_demo(client):
    res = client.post("/api/auth/login", json={"email": "demo@athletefit.local", "password": "athletefit-demo"})
    assert res.status_code == 200
    data = res.json()
    assert "token" in data
    assert data["athlete"]["sport"] == "Running"
    return data["token"]

def test_foods_endpoints(client):
    res = client.get("/api/foods")
    assert res.status_code == 200
    foods = res.json()
    assert len(foods) > 0
    assert "food_name" in foods[0]
    assert "calories" in foods[0]
    assert "protein_g" in foods[0]

    search_res = client.get("/api/foods/search?q=oats")
    assert search_res.status_code == 200
    results = search_res.json()
    assert len(results) > 0
    assert any("oats" in f["food_name"].lower() for f in results)

def test_meal_templates(client):
    res = client.get("/api/meals/templates")
    assert res.status_code == 200
    templates = res.json()
    assert len(templates) > 0
    assert "total_calories" in templates[0]

def test_authenticated_flow(client):
    token = test_login_demo(client)
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Check-in
    checkin_payload = {
        "mood": 5,
        "sleep_hours": 8.0,
        "sleep_quality": 8,
        "recovery": 3,
        "energy": 8,
        "motivation": 7,
        "stress": 2,
        "soreness": 3,
        "fatigue": 2,
        "pain": 0,
        "injury": False,
        "rest_requirement": 0,
    }
    c_res = client.post("/api/checkins", json=checkin_payload, headers=headers)
    assert c_res.status_code == 200
    c_data = c_res.json()
    assert "readiness" in c_data
    assert "recovery" in c_data

    # 2. Running activity
    act_payload = {
        "duration_minutes": 45.0,
        "distance_km": 7.5,
        "rpe": 6,
        "workout_type": "easy run",
        "notes": "Morning aerobic run",
    }
    a_res = client.post("/api/running/activities", json=act_payload, headers=headers)
    assert a_res.status_code == 200
    a_data = a_res.json()
    assert a_data["training_load"] == 270.0
    assert a_data["average_pace"] == 6.0

    # 3. Hydration
    h_res = client.post("/api/hydration", json={"amount_ml": 500}, headers=headers)
    assert h_res.status_code == 200
    h_data = h_res.json()
    assert h_data["consumed_ml"] >= 500.0

    # 4. Plan today
    p_res = client.get("/api/plan/today", headers=headers)
    assert p_res.status_code == 200
    p_data = p_res.json()
    assert "workout" in p_data
    assert "nutrition" in p_data
    assert "hydration" in p_data

    # 5. Dashboard today
    d_res = client.get("/api/dashboard/today", headers=headers)
    assert d_res.status_code == 200
    d_data = d_res.json()
    assert d_data["athlete"]["sport"] == "Running"
    assert d_data["status"] == "ok"

    # 6. Analytics
    an_res = client.get("/api/analytics/overview?days=7", headers=headers)
    assert an_res.status_code == 200
    an_data = an_res.json()
    assert "readiness" in an_data
    assert "running" in an_data
