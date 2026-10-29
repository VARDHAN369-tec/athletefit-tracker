from __future__ import annotations
from typing import Mapping, Any

def recovery_category(score: float) -> str:
    if score >= 90:
        return "Excellent"
    if score >= 75:
        return "Good"
    if score >= 60:
        return "Moderate"
    if score >= 40:
        return "Low"
    return "Very Low"

def calculate_recovery(values: Mapping[str, Any]) -> dict:
    """Calculate recovery score (0-100) based on sleep, recovery feeling, soreness, stress, fatigue."""
    sleep_quality = float(values.get("sleep_quality", 0) or 0)
    sleep_hours = float(values.get("sleep_hours", 0) or 0)
    recovery_feeling = float(values.get("recovery", 0) or 0) # 1 to 4
    soreness = float(values.get("soreness", 0) or 0)
    stress = float(values.get("stress", 0) or 0)
    fatigue = float(values.get("fatigue", 0) or 0)

    # Formula balancing positive regenerative components against fatigue drains
    raw_score = (
        sleep_quality * 4.0
        + sleep_hours * 3.0
        + recovery_feeling * 10.0
        - soreness * 2.0
        - stress * 1.5
        - fatigue * 1.5
    )

    score = int(round(max(0.0, min(100.0, raw_score))))
    return {
        "score": score,
        "category": recovery_category(score),
    }
