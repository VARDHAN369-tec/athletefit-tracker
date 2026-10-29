from __future__ import annotations
from typing import Any
from ..models.checkin import DailyCheckin

def recommend_recovery_actions(checkin: DailyCheckin | None, hydration: dict, fatigue: dict) -> list[dict]:
    """Provide explainable, deterministic recovery guidance based on sleep, soreness, stress, and hydration."""
    guidelines = []
    if not checkin:
        return guidelines

    # Sleep check
    if checkin.sleep_hours < 7.0:
        guidelines.append({
            "category": "recovery",
            "action": "Prioritize 8+ hours of sleep tonight",
            "reason": f"Logged sleep duration was {checkin.sleep_hours} hours. Sleep is the primary physiological window for human growth hormone release and myofibrillar repair.",
            "priority": "high",
        })

    # Soreness check
    if checkin.soreness >= 6:
        guidelines.append({
            "category": "recovery",
            "action": "Targeted foam rolling and active lower-body mobility",
            "reason": f"Muscle soreness rated {checkin.soreness}/10 indicates localized tissue fatigue. 15 minutes of gentle myofascial release stimulates capillary blood flow.",
            "priority": "medium",
        })

    # Stress check
    if checkin.stress >= 7:
        guidelines.append({
            "category": "recovery",
            "action": "Parasympathetic breathing (box breathing / 4-7-8)",
            "reason": f"Elevated stress ({checkin.stress}/10) impairs heart rate variability recovery. 10 minutes of slow diaphragmatic breathing reduces cortisol.",
            "priority": "medium",
        })

    # Hydration check
    remaining_water = hydration.get("remaining_ml", 0)
    if remaining_water > 1000:
        guidelines.append({
            "category": "recovery",
            "action": f"Rehydrate with {round(remaining_water / 1000.0, 1)} L over the remaining day",
            "reason": "Hydration is essential for intracellular glycogen synthesis and joint lubrication.",
            "priority": "medium",
        })

    return guidelines
