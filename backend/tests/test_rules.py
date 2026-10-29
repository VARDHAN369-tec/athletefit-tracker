from app.models.workout_plan import WorkoutPlan
from app.models.checkin import DailyCheckin
from app.models.athlete import Athlete
from app.rules.running_workout_rules import recommend_running_workout
from app.rules.nutrition_rules import recommend_nutrition_plan

def make_test_plans():
    return [
        WorkoutPlan(id=1, name="Easy aerobic base run", workout_type="easy run", goal="endurance", difficulty="easy", duration_minutes=45, warmup="", main_workout="", cooldown="", target_rpe="3-5", description=""),
        WorkoutPlan(id=2, name="Active recovery run", workout_type="recovery run", goal="recovery", difficulty="easy", duration_minutes=30, warmup="", main_workout="", cooldown="", target_rpe="2-3", description=""),
        WorkoutPlan(id=3, name="Controlled lactate tempo run", workout_type="tempo run", goal="performance improvement", difficulty="moderate", duration_minutes=50, warmup="", main_workout="", cooldown="", target_rpe="6-8", description=""),
        WorkoutPlan(id=4, name="Rest and tissue restoration", workout_type="rest/recovery", goal="recovery", difficulty="easy", duration_minutes=20, warmup="", main_workout="", cooldown="", target_rpe="1-2", description=""),
    ]

def test_workout_rule_safety_on_pain():
    plans = make_test_plans()
    athlete = Athlete(weight_kg=70, running_goal="endurance")
    checkin = DailyCheckin(pain=2, injury=True, readiness_score=75, soreness=4)
    rec = recommend_running_workout(checkin, {"risk": "LOW"}, plans, [], athlete)
    assert rec["status"] == "safety"
    assert "contraindicated" in rec["reason"].lower() or "pain" in rec["reason"].lower()
    assert rec["plan"].workout_type in ["rest/recovery", "recovery run"]

def test_workout_rule_low_readiness():
    plans = make_test_plans()
    athlete = Athlete(weight_kg=70, running_goal="endurance")
    checkin = DailyCheckin(pain=0, injury=False, readiness_score=35, soreness=5)
    rec = recommend_running_workout(checkin, {"risk": "LOW"}, plans, [], athlete)
    assert rec["plan"].workout_type in ["rest/recovery", "recovery run"]

def test_workout_rule_high_readiness_endurance():
    plans = make_test_plans()
    athlete = Athlete(weight_kg=70, running_goal="performance improvement")
    checkin = DailyCheckin(pain=0, injury=False, readiness_score=85, soreness=2)
    rec = recommend_running_workout(checkin, {"risk": "LOW", "training_load_7d": 400}, plans, [], athlete)
    assert rec["status"] == "ok"
    assert rec["plan"].workout_type == "tempo run"
