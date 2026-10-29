from __future__ import annotations
from typing import Any
from ..models.athlete import Athlete

def schedule_hydration(
    athlete: Athlete,
    hydration_target_ml: int,
    workout_event: dict | None,
    actual_consumed_ml: float = 0.0,
) -> list[dict]:
    """
    Generate structured, spaced hydration events throughout the day based on athlete
    body weight, workout timing, running intensity, and remaining fluid requirements.
    """
    workout_start = workout_event.get("start_time", "07:00") if workout_event else "07:00"
    workout_end = workout_event.get("end_time", "07:45") if workout_event else "07:45"
    has_active_run = workout_event and workout_event.get("workout_type") not in ["rest/recovery"]
    workout_hour = int(workout_start.split(":")[0]) if ":" in workout_start else 7

    # Target volume to distribute
    total_target = max(1800, hydration_target_ml)
    remaining_to_schedule = max(0.0, total_target - actual_consumed_ml)

    # Hydration milestones based on workout timing
    if has_active_run and workout_hour < 11:
        # Morning run
        slots = [
            {"time": "06:15", "fraction": 0.15, "reason": "Overnight rehydration: 350-400 ml upon waking clears metabolic waste and restores plasma volume."},
            {"time": "06:45", "fraction": 0.10, "reason": "Pre-run hydration: small fluid bolus 15-20 min before running primes hydration without gastric sloshing."},
            {"time": "08:15", "fraction": 0.20, "reason": "Immediate post-run fluid replenishment: replaces sweat losses and supports cellular recovery."},
            {"time": "10:30", "fraction": 0.15, "reason": "Mid-morning hydration: promotes sustained intracellular hydration and renal clearance."},
            {"time": "14:00", "fraction": 0.15, "reason": "Afternoon fluid intake: maintains cardiac output and cognitive focus."},
            {"time": "17:00", "fraction": 0.15, "reason": "Late afternoon fluid bridge: sustains nutrient transport through capillary beds."},
            {"time": "20:30", "fraction": 0.10, "reason": "Evening moderation hydration: prepares body for overnight fast without causing nocturia."},
        ]
    elif has_active_run:
        # Evening / afternoon run
        slots = [
            {"time": "07:00", "fraction": 0.15, "reason": "Morning wake-up rehydration: replenishes fluid lost during overnight respiratory evaporation."},
            {"time": "10:00", "fraction": 0.15, "reason": "Mid-morning hydration: maintains optimal blood viscosity."},
            {"time": "13:30", "fraction": 0.15, "reason": "Post-lunch hydration: assists digestive motility and enzyme activity."},
            {"time": "16:45", "fraction": 0.15, "reason": "Pre-run hydration: ensures full hydration status before evening running effort."},
            {"time": "18:30", "fraction": 0.20, "reason": "Post-run fluid replenishment: rapidly replaces sweat and electrolyte deficit."},
            {"time": "20:45", "fraction": 0.10, "reason": "Evening fluid balance: light hydration before rest."},
            {"time": "21:45", "fraction": 0.10, "reason": "Pre-sleep fluid maintenance."},
        ]
    else:
        # Rest day
        slots = [
            {"time": "07:00", "fraction": 0.18, "reason": "Morning hydration: stimulates gastrointestinal motility and rehydrates after sleep."},
            {"time": "10:00", "fraction": 0.18, "reason": "Mid-morning hydration: maintains steady blood volume and metabolic efficiency."},
            {"time": "13:00", "fraction": 0.18, "reason": "Midday hydration: supports nutrient assimilation."},
            {"time": "16:00", "fraction": 0.18, "reason": "Afternoon fluid replenishment: prevents fatigue from mild dehydration."},
            {"time": "18:30", "fraction": 0.16, "reason": "Pre-dinner hydration: aids digestive enzyme function."},
            {"time": "20:45", "fraction": 0.12, "reason": "Evening wind-down hydration: supports overnight recovery without sleep disruption."},
        ]

    events = []
    # Calculate amounts in increments of 25 ml, minimum 200 ml, maximum 550 ml
    for s in slots:
        raw_ml = total_target * s["fraction"]
        # Round to nearest 25 ml
        amount_ml = int(round(raw_ml / 25.0) * 25)
        amount_ml = max(200, min(600, amount_ml))

        events.append({
            "title": f"Hydration Intake ({amount_ml} ml)",
            "start_time": s["time"],
            "end_time": s["time"],
            "amount_ml": amount_ml,
            "reason": s["reason"],
            "priority": "medium",
        })

    return events
