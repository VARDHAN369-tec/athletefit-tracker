from __future__ import annotations
from datetime import datetime, date, timedelta
from typing import Any
from ..models.athlete import Athlete
from ..models.checkin import DailyCheckin
from ..models.workout_plan import WorkoutPlan
from ..models.running import RunningActivity

def add_minutes_to_time_str(time_str: str, minutes: int) -> str:
    """Add minutes to a HH:MM string and return HH:MM."""
    try:
        parts = time_str.split(":")
        h, m = int(parts[0]), int(parts[1])
    except Exception:
        h, m = 7, 0
    total = h * 60 + m + int(minutes)
    h_new = (total // 60) % 24
    m_new = total % 60
    return f"{h_new:02d}:{m_new:02d}"

def schedule_running_workout(
    athlete: Athlete,
    checkin: DailyCheckin | None,
    fatigue: dict,
    plans: list[WorkoutPlan],
    recent_activities: list[RunningActivity],
    plan_date: date,
) -> dict:
    """
    Select an appropriate running workout from predefined MySQL templates using
    deterministic, rule-based logic and athlete constraints. Strictly no AI.
    """
    by_type = {p.workout_type.lower(): p for p in plans}

    readiness_score = checkin.readiness_score if checkin and checkin.readiness_score is not None else None
    soreness = checkin.soreness if checkin else 0
    pain = checkin.pain if checkin else 0
    injury = bool(checkin.injury) if checkin else False
    fatigue_risk = fatigue.get("risk")
    load_7d = fatigue.get("training_load_7d", 0.0)

    # Check for hard workout in the last 24-48 hours
    yesterday = plan_date - timedelta(days=1)
    two_days_ago = plan_date - timedelta(days=2)
    had_recent_hard = any(
        a.date >= two_days_ago
        and (
            (a.rpe or 0) >= 7
            or (a.workout_type or "").lower() in ["interval run", "speed session", "time trial", "tempo run", "hill run"]
        )
        for a in recent_activities
    )

    goal = (athlete.running_goal or "endurance").lower()
    event_str = (athlete.running_event or "").lower()

    source_metrics = {
        "readiness_score": readiness_score,
        "soreness": soreness,
        "pain": pain,
        "injury": injury,
        "fatigue_risk": fatigue_risk,
        "training_load_7d": load_7d,
        "recent_hard_session": had_recent_hard,
        "running_goal": athlete.running_goal,
        "running_event": athlete.running_event,
    }

    selected_plan: WorkoutPlan | None = None
    reason: str = ""
    priority: str = "medium"
    safety_warning: str | None = None
    workout_objective: str = ""

    # RULE 1: SAFETY RULE — Pain reported or active injury
    if pain >= 2 or injury:
        selected_plan = by_type.get("rest/recovery") or by_type.get("recovery run")
        priority = "high"
        safety_warning = "Safety Alert: Running impact is contraindicated due to pain or injury."
        reason = (
            f"Significant musculoskeletal pain ({pain}/10) or active injury was reported in morning check-in. "
            "Aggressive training is withheld to prevent tissue damage. Non-impact restoration is scheduled."
        )
        workout_objective = "Facilitate tissue healing, reduce inflammation, and prevent aggravation of symptoms."

    # RULE 2: Very Low Readiness (< 40) or no checkin fallback policy
    elif checkin is None:
        # Fallback provisional plan when morning checkin is not yet submitted
        selected_plan = by_type.get("easy run") or by_type.get("recovery run")
        priority = "medium"
        reason = (
            "Provisional aerobic session scheduled based on baseline endurance profile. "
            "Complete your morning check-in to calibrate intensity to authoritative readiness."
        )
        workout_objective = "Maintain baseline aerobic conditioning under provisional parameters."

    elif readiness_score is not None and readiness_score < 40:
        selected_plan = by_type.get("rest/recovery") or by_type.get("recovery run")
        priority = "high"
        reason = (
            f"Readiness is critically low ({readiness_score}/100), indicating systemic autonomic fatigue or sleep deficit. "
            "High-impact loading is replaced with gentle mobility and passive recovery."
        )
        workout_objective = "Parasympathetic regeneration and muscular stress reduction."

    # RULE 3: Low Readiness (< 60), High Fatigue Risk, or Severe Soreness (>= 7)
    elif (readiness_score is not None and readiness_score < 60) or fatigue_risk == "HIGH" or soreness >= 7:
        selected_plan = by_type.get("recovery run") or by_type.get("easy run")
        priority = "high"
        reasons_list = []
        if readiness_score is not None and readiness_score < 60:
            reasons_list.append(f"low readiness ({readiness_score}/100)")
        if fatigue_risk == "HIGH":
            reasons_list.append("elevated fatigue risk")
        if soreness >= 7:
            reasons_list.append(f"elevated muscle soreness ({soreness}/10)")
        reason = (
            f"Workload reduced due to {', '.join(reasons_list)}. "
            "Active recovery run selected to stimulate capillary perfusion without exacerbating muscular strain."
        )
        workout_objective = "Active metabolic clearance and blood circulation without mechanical stress."

    # RULE 4: Moderate Readiness (60 - 74) OR Recent Hard Workout in 48h OR Elevated 7d Load
    elif (readiness_score is not None and readiness_score < 75) or had_recent_hard or load_7d > 850:
        selected_plan = by_type.get("easy run") or by_type.get("recovery run")
        priority = "medium"
        if had_recent_hard:
            reason = (
                "You recently completed a high-intensity session; an easy aerobic run maintains cardiovascular volume "
                "while allowing myofibrillar protein synthesis and muscle recovery."
            )
        elif load_7d > 850:
            reason = (
                f"Cumulative 7-day running load is elevated ({round(load_7d)} AU). "
                "An easy aerobic run is prescribed to consolidate endurance safely without overreaching."
            )
        else:
            reason = (
                f"Moderate readiness ({readiness_score}/100) supports a steady aerobic base run rather than a demanding speed or tempo session."
            )
        workout_objective = "Aerobic base maintenance and mitochondrial density development."

    # RULE 5: High Readiness (>= 75) & Low/Moderate Fatigue — Quality Session Aligned with Goal
    else:
        priority = "medium"
        if "speed" in goal or "speed" in event_str:
            selected_plan = by_type.get("interval run") or by_type.get("speed session") or by_type.get("tempo run")
            reason = (
                f"High readiness ({readiness_score}/100) and speed-oriented target justify high-velocity intervals "
                "to stimulate VO2 max power and anaerobic tolerance."
            )
            workout_objective = "Maximal aerobic velocity, stroke volume expansion, and neuromuscular recruitment."
        elif "5k" in goal or "5k" in event_str:
            selected_plan = by_type.get("interval run") or by_type.get("time trial") or by_type.get("tempo run")
            reason = (
                f"Readiness ({readiness_score}/100) is primed for 5K-specific intervals to build sustained race pace efficiency."
            )
            workout_objective = "5K race pace conditioning and lactate tolerance."
        elif "10k" in goal or "10k" in event_str:
            selected_plan = by_type.get("tempo run") or by_type.get("interval run") or by_type.get("long run")
            reason = (
                f"Optimal readiness ({readiness_score}/100) enables a controlled lactate threshold tempo run, "
                "the key physiological pillar for 10K racing success."
            )
            workout_objective = "Lactate threshold elevation and sustained stamina at target pace."
        elif "half-marathon" in goal or "marathon" in goal or "marathon" in event_str:
            selected_plan = by_type.get("long run") or by_type.get("tempo run") or by_type.get("easy run")
            reason = (
                f"Strong recovery ({readiness_score}/100) permits an aerobic endurance long run to train glycogen economy "
                "and muscular endurance for distance events."
            )
            workout_objective = "Submaximal lipid oxidation, fatigue resistance, and musculoskeletal stamina."
        elif "strength" in goal or "hill" in goal:
            selected_plan = by_type.get("hill run") or by_type.get("tempo run")
            reason = (
                f"Readiness ({readiness_score}/100) enables hill repeats to develop gluteal/calf power and stride drive."
            )
            workout_objective = "Muscular endurance and explosive running economy."
        else:
            # General endurance
            selected_plan = by_type.get("easy run") or by_type.get("long run") or by_type.get("tempo run")
            reason = (
                f"Readiness ({readiness_score}/100) is solid. Aerobic base run selected to build cardiovascular capacity."
            )
            workout_objective = "Steady aerobic conditioning and cardiovascular efficiency."

    # Fallback if specific plan was not matched in dictionary
    if not selected_plan and plans:
        selected_plan = plans[0]
        reason = reason or "Selected standard baseline running session from database."
        workout_objective = workout_objective or "General running conditioning."

    # Determine timing
    start_time = athlete.preferred_workout_time or "07:00"
    duration = selected_plan.duration_minutes if selected_plan else 45
    end_time = add_minutes_to_time_str(start_time, duration)

    return {
        "plan": selected_plan,
        "workout_type": selected_plan.workout_type if selected_plan else "easy run",
        "title": f"Running Workout: {selected_plan.name}" if selected_plan else "Running Workout",
        "description": selected_plan.description if selected_plan else "Scheduled running session.",
        "start_time": start_time,
        "end_time": end_time,
        "duration_minutes": duration,
        "distance_km": float(selected_plan.distance_km) if selected_plan and selected_plan.distance_km else None,
        "target_rpe": str(selected_plan.target_rpe) if selected_plan else "4-6",
        "warmup": selected_plan.warmup if selected_plan else "10 min dynamic warm-up",
        "main_workout": selected_plan.main_workout if selected_plan else "30 min steady run",
        "cooldown": selected_plan.cooldown if selected_plan else "5 min walking cooldown",
        "workout_objective": workout_objective,
        "reason": reason,
        "priority": priority,
        "safety_warning": safety_warning,
        "source_metrics": source_metrics,
    }
