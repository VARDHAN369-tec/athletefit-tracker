from __future__ import annotations
from typing import Any

def calculate_fatigue_risk(checkins: list[Any], recent_activities: list[Any]) -> dict:
    """Evaluate fatigue risk (LOW, MODERATE, HIGH) based on multi-day trends. No AI, explainable rules."""
    if len(checkins) < 2:
        return {
            "status": "insufficient_data",
            "risk": None,
            "reasons": ["At least two daily check-ins are required to evaluate trends and fatigue accumulation."],
            "training_load_7d": round(sum((float(a.duration_minutes or 0) * float(a.rpe or 0)) for a in recent_activities), 1) if recent_activities else 0.0,
        }

    latest, previous = checkins[0], checkins[1]
    reasons: list[str] = []

    # 1. Readiness decline check
    if latest.readiness_score is not None and previous.readiness_score is not None:
        if latest.readiness_score < (previous.readiness_score - 10):
            reasons.append(f"Daily readiness declined significantly (dropped from {previous.readiness_score} to {latest.readiness_score}).")

    # 2. Sleep duration decline check
    if latest.sleep_hours is not None and previous.sleep_hours is not None:
        if latest.sleep_hours < (previous.sleep_hours - 1.0):
            reasons.append(f"Sleep duration dropped by {round(previous.sleep_hours - latest.sleep_hours, 1)} hours compared to yesterday.")

    # 3. Soreness threshold
    if latest.soreness >= 7:
        reasons.append(f"Elevated muscle soreness reported ({latest.soreness}/10).")

    # 4. Stress threshold
    if latest.stress >= 8:
        reasons.append(f"Elevated psychological or physical stress level ({latest.stress}/10).")

    # 5. Energy deficit
    if latest.energy <= 3:
        reasons.append(f"Low subjective energy level reported ({latest.energy}/10).")

    # 6. Cumulative 7-day training load
    load_7d = sum(float(a.duration_minutes or 0) * float(a.rpe or 0) for a in recent_activities)
    if load_7d > 900:
        reasons.append(f"Cumulative 7-day running training load is high ({round(load_7d)} AU).")

    if len(reasons) >= 3 or (latest.soreness >= 8 and load_7d > 800):
        risk = "HIGH"
    elif len(reasons) >= 1:
        risk = "MODERATE"
    else:
        risk = "LOW"
        reasons = ["Training load and recovery signals remain well balanced."]

    return {
        "status": "ok",
        "risk": risk,
        "reasons": reasons,
        "training_load_7d": round(load_7d, 1),
    }
