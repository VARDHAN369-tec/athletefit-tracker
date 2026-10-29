from __future__ import annotations
from datetime import date, timedelta
from typing import Any
from ..models.workout_plan import WorkoutPlan
from ..models.checkin import DailyCheckin
from ..models.athlete import Athlete
from ..models.running import RunningActivity

def recommend_running_workout(
    checkin: DailyCheckin | None,
    fatigue: dict,
    plans: list[WorkoutPlan],
    recent_activities: list[RunningActivity],
    athlete: Athlete,
) -> dict:
    """Recommend a running workout from the predefined database using deterministic, traceable rules. No AI."""
    by_type = {p.workout_type.lower(): p for p in plans}
    
    if not checkin:
        return {
            "status": "checkin_required",
            "plan": None,
            "category": "workout",
            "recommendation": "Morning Check-In Required",
            "reason": "Complete your daily readiness check-in to receive a personalized running workout recommendation.",
            "priority": "high",
            "source_metrics": {},
            "safety_warning": None,
        }

    readiness_score = checkin.readiness_score or 0
    soreness = checkin.soreness
    pain = checkin.pain
    injury = checkin.injury
    fatigue_risk = fatigue.get("risk")
    load_7d = fatigue.get("training_load_7d", 0.0)

    # Check for hard workout in the last 24-48 hours
    yesterday = date.today() - timedelta(days=1)
    had_recent_hard = any(
        a.date >= yesterday and (a.rpe >= 7 or a.workout_type in ["interval run", "speed session", "time trial", "tempo run"])
        for a in recent_activities
    )

    source_metrics = {
        "readiness_score": readiness_score,
        "soreness": soreness,
        "pain": pain,
        "injury": injury,
        "fatigue_risk": fatigue_risk,
        "training_load_7d": load_7d,
        "recent_hard_session": had_recent_hard,
        "running_goal": athlete.running_goal,
    }

    # RULE 1: SAFETY RULE — Active medical restrictions, injuries, pain reported, or very high soreness
    has_medical_restrictions = False
    medical_restriction_detail = None
    if athlete and getattr(athlete, "health_profile", None):
        hp = athlete.health_profile
        if hp.has_activity_restrictions or hp.exercise_restrictions:
            has_medical_restrictions = True
            medical_restriction_detail = hp.exercise_restrictions or "Healthcare professional exercise restrictions on file"
        elif hp.injury_status == "active" and hp.existing_injuries:
            has_medical_restrictions = True
            medical_restriction_detail = f"Active injury reported: {hp.existing_injuries}"

    if pain >= 2 or injury or has_medical_restrictions:
        plan = by_type.get("rest/recovery") or by_type.get("recovery run")
        caution_msg = (
            f"Health restriction alert: {medical_restriction_detail}. High-impact or aggressive running is restricted."
            if has_medical_restrictions and not (pain >= 2 or injury)
            else "Significant pain or possible injury was reported. Aggressive running is contraindicated. Seek qualified medical evaluation if symptoms persist."
        )
        return {
            "status": "safety",
            "plan": plan,
            "category": "workout",
            "recommendation": plan.name if plan else "Rest and mobility",
            "reason": caution_msg,
            "priority": "high",
            "source_metrics": source_metrics,
            "safety_warning": "Safety alert: Non-impact recovery recommended based on recorded health profile and current symptoms.",
        }

    # RULE 2: Very Low Readiness (< 40)
    if readiness_score < 40:
        plan = by_type.get("rest/recovery") or by_type.get("recovery run")
        return {
            "status": "ok",
            "plan": plan,
            "category": "workout",
            "recommendation": plan.name if plan else "Rest and gentle mobility",
            "reason": f"Very low readiness ({readiness_score}/100) indicates significant autonomic or muscular depletion. Non-impact rest or light mobility is recommended.",
            "priority": "high",
            "source_metrics": source_metrics,
            "safety_warning": None,
        }

    # RULE 3: Low Readiness (< 60) OR High Fatigue Risk OR High Soreness
    if readiness_score < 60 or fatigue_risk == "HIGH" or soreness >= 7:
        plan = by_type.get("recovery run") or by_type.get("easy run")
        reason_detail = []
        if readiness_score < 60:
            reason_detail.append(f"low readiness ({readiness_score}/100)")
        if fatigue_risk == "HIGH":
            reason_detail.append("high fatigue risk")
        if soreness >= 7:
            reason_detail.append(f"high muscle soreness ({soreness}/10)")
            
        return {
            "status": "ok",
            "plan": plan,
            "category": "workout",
            "recommendation": plan.name if plan else "Active recovery run",
            "reason": f"Reduced workload prescribed due to {', '.join(reason_detail)}. Active recovery will flush metabolic waste without adding fatigue.",
            "priority": "high",
            "source_metrics": source_metrics,
            "safety_warning": None,
        }

    # RULE 4: Moderate Readiness (60 - 74)
    if readiness_score < 75 or had_recent_hard or load_7d > 850:
        plan = by_type.get("easy run") or by_type.get("recovery run")
        reason = "Moderate readiness supports a controlled aerobic base run rather than a high-intensity threshold session."
        if had_recent_hard:
            reason = "You completed a hard session recently; an easy aerobic run allows aerobic maintenance while muscle fibers regenerate."
        elif load_7d > 850:
            reason = f"7-day running load ({round(load_7d)} AU) is elevated; an easy run maintains volume safely."
            
        return {
            "status": "ok",
            "plan": plan,
            "category": "workout",
            "recommendation": plan.name if plan else "Easy aerobic base run",
            "reason": reason,
            "priority": "medium",
            "source_metrics": source_metrics,
            "safety_warning": None,
        }

    # RULE 5: Good / Excellent Readiness (>= 75) — Prescribe Quality Workout based on Running Goal
    goal = (athlete.running_goal or "endurance").lower()
    if "speed" in goal:
        plan = by_type.get("interval run") or by_type.get("speed session") or by_type.get("tempo run")
        reason = f"Excellent readiness ({readiness_score}/100) and speed goal align for high-intensity VO2 max intervals."
    elif "race" in goal or "performance" in goal:
        plan = by_type.get("tempo run") or by_type.get("time trial") or by_type.get("interval run")
        reason = f"High readiness ({readiness_score}/100) enables a threshold-building controlled tempo run."
    elif "strength" in goal or "hill" in goal:
        plan = by_type.get("hill run") or by_type.get("tempo run")
        reason = f"Good recovery and readiness ({readiness_score}/100) allow muscular power work via hill repeats."
    else:
        # Default endurance goal
        plan = by_type.get("long run") or by_type.get("tempo run") or by_type.get("easy run")
        reason = f"Good readiness ({readiness_score}/100) and low fatigue risk support an aerobic endurance volume session."

    return {
        "status": "ok",
        "plan": plan or by_type.get("easy run"),
        "category": "workout",
        "recommendation": plan.name if plan else "Aerobic run",
        "reason": reason,
        "priority": "normal",
        "source_metrics": source_metrics,
        "safety_warning": None,
    }
