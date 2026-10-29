from __future__ import annotations
from typing import Mapping, Any

# Configurable authoritative weights for readiness score
READINESS_WEIGHTS: dict[str, float] = {
    "sleep_hours": 3.0,
    "sleep_quality": 3.0,
    "energy": 2.5,
    "recovery": 4.0,
    "mood": 2.0,
    "stress": -1.0,
    "soreness": -1.5,
    "pain": -12.0,
    "rest_requirement": -3.0,
}

def readiness_category(score: float) -> str:
    if score >= 90:
        return "Excellent"
    if score >= 75:
        return "Good"
    if score >= 60:
        return "Moderate"
    if score >= 40:
        return "Low"
    return "Very Low"

def calculate_readiness(values: Mapping[str, Any], weights: dict[str, float] | None = None) -> dict:
    """Calculate daily readiness score (0-100) using configurable weights. Backend authoritative."""
    w = weights or READINESS_WEIGHTS
    factors = {key: float(values.get(key, 0) or 0) for key in w}
    
    # Calculate weighted sum
    raw_score = sum(factors[k] * w[k] for k in w)
    
    # Bound between 0 and 100
    score = int(round(max(0.0, min(100.0, raw_score))))
    cat = readiness_category(score)

    return {
        "score": score,
        "category": cat,
        "input_factors": factors,
        "weights": w,
    }
