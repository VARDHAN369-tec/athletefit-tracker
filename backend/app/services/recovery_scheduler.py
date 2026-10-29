from __future__ import annotations
from typing import Any
from ..models.checkin import DailyCheckin
from ..models.athlete import Athlete

def schedule_recovery_events(
    athlete: Athlete,
    checkin: DailyCheckin | None,
    workout_event: dict | None,
    fatigue: dict,
) -> list[dict]:
    """
    Generate recovery events calibrated to morning biomarkers, workout demands,
    soreness, and sleep timing. Strictly rule-based, no AI.
    """
    events = []
    soreness = checkin.soreness if checkin else 0
    stress = checkin.stress if checkin else 0
    readiness_score = checkin.readiness_score if checkin and checkin.readiness_score is not None else 75
    pain = checkin.pain if checkin else 0
    injury = bool(checkin.injury) if checkin else False

    workout_start = workout_event.get("start_time", "07:00") if workout_event else "07:00"
    workout_end = workout_event.get("end_time", "07:45") if workout_event else "07:45"
    is_active_run = workout_event and workout_event.get("workout_type") not in ["rest/recovery"]

    # 1. Post-run Cool-down & Lower-body Mobility (immediately following running workout)
    if is_active_run:
        events.append({
            "title": "Post-Run Cool-down & Myofascial Stretches",
            "start_time": workout_end,
            "end_time": workout_end,  # or 15m later
            "duration_minutes": 15,
            "priority": "high",
            "description": "5 minutes gentle walking followed by static calf, hamstring, quad, and hip flexor stretches (hold each stretch 30s).",
            "reason": "Gradual deceleration lowers heart rate safely, flushes lactic acid, and restores resting sarcomere muscle length.",
        })

    # 2. Pain or Injury / High Soreness targeted protocol
    if pain >= 2 or injury or soreness >= 7:
        events.append({
            "title": "Targeted Tissue Care & Gentle Mobility",
            "start_time": "15:30",
            "end_time": "15:50",
            "duration_minutes": 20,
            "priority": "high",
            "description": "Non-weight-bearing ankle rotations, gentle piriformis stretch, and cold/warm therapy to symptomatic areas. Do not force painful ranges.",
            "reason": (
                f"Elevated soreness ({soreness}/10) or pain signal ({pain}/10) requires active non-impact tissue care "
                "to encourage microvascular circulation and reduce focal tension."
            ),
        })
    elif is_active_run and workout_event.get("target_rpe", "5") in ["7", "8", "9", "10", "7-9", "8-9", "9-10"]:
        # Hard session recovery protocol
        events.append({
            "title": "Afternoon Foam Rolling & Hip Mobility",
            "start_time": "16:00",
            "end_time": "16:20",
            "duration_minutes": 20,
            "priority": "medium",
            "description": "Targeted foam rolling of IT bands, quadriceps, glutes, and calves (60-90s per muscle group).",
            "reason": "High-intensity workout generates myofibrillar tension; self-myofascial release promotes fascial hydration and reduces delayed onset soreness.",
        })

    # 3. High Stress / Autonomic Downregulation
    if stress >= 6 or readiness_score < 50:
        events.append({
            "title": "Parasympathetic Downregulation Breathing",
            "start_time": "18:30",
            "end_time": "18:45",
            "duration_minutes": 15,
            "priority": "medium",
            "description": "Box breathing (4s inhale, 4s hold, 4s exhale, 4s hold) or 4-7-8 breathing in a quiet, dimly lit space.",
            "reason": f"Elevated stress ({stress}/10) activates sympathetic drive; paced diaphragmatic breathing stimulates vagal tone and heart rate variability.",
        })

    # 4. Night-time Wind-down & Sleep Preparation
    sleep_time = athlete.preferred_sleep_time or "22:30"
    # Calculate 45 minutes before sleep
    try:
        sh, sm = map(int, sleep_time.split(":"))
        total = sh * 60 + sm - 45
        wh_new = (total // 60) % 24
        wm_new = total % 60
        winddown_start = f"{wh_new:02d}:{wm_new:02d}"
    except Exception:
        winddown_start = "21:45"

    events.append({
        "title": "Sleep Hygiene & Wind-Down Protocol",
        "start_time": winddown_start,
        "end_time": sleep_time,
        "duration_minutes": 45,
        "priority": "high",
        "description": "Dim overhead lighting, discontinue screen exposure, hydrate with 150ml water, and maintain cool room temperature (~18-20°C).",
        "reason": "Sleep is the premier physiological restorative window for human growth hormone secretion, cellular repair, and central nervous recovery.",
    })

    return events
