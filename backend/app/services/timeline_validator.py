from __future__ import annotations
from typing import Any
from ..models.athlete import Athlete

def time_to_minutes(time_str: str) -> int:
    try:
        parts = time_str.split(":")
        return int(parts[0]) * 60 + int(parts[1])
    except Exception:
        return 0

def minutes_to_time(minutes: int) -> str:
    m = max(0, min(1439, minutes))
    h = m // 60
    rem = m % 60
    return f"{h:02d}:{rem:02d}"

def validate_and_merge_timeline(
    athlete: Athlete,
    workout_event: dict | None,
    meal_events: list[dict],
    hydration_events: list[dict],
    recovery_events: list[dict],
) -> list[dict]:
    """
    Merge all daily scheduled events into a unified chronological timetable,
    validating bounds (wake time to sleep time), adjusting any overlapping events deterministically,
    and sorting chronologically.
    """
    wake_time = athlete.preferred_wake_up_time or "06:30"
    sleep_time = athlete.preferred_sleep_time or "22:30"
    wake_min = time_to_minutes(wake_time)
    sleep_min = time_to_minutes(sleep_time)

    all_events: list[dict] = []

    # 1. Workout Event
    if workout_event:
        w_start = time_to_minutes(workout_event["start_time"])
        w_dur = int(workout_event.get("duration_minutes", 45))
        w_end = w_start + w_dur

        # Clamp inside day
        if w_start < wake_min:
            w_start = wake_min
            w_end = w_start + w_dur
        if w_end > sleep_min:
            w_end = sleep_min
            w_start = max(wake_min, w_end - w_dur)

        workout_event["start_time"] = minutes_to_time(w_start)
        workout_event["end_time"] = minutes_to_time(w_end)
        workout_event["event_type"] = "workout"
        all_events.append(workout_event)

    # 2. Meal Events
    for m in meal_events:
        m_start = time_to_minutes(m["start_time"])
        m_end = time_to_minutes(m["end_time"])
        if m_end <= m_start:
            m_end = m_start + 30

        # Avoid direct collision with workout
        if workout_event:
            w_start = time_to_minutes(workout_event["start_time"])
            w_end = time_to_minutes(workout_event["end_time"])
            # If meal overlaps workout
            if not (m_end <= w_start or m_start >= w_end):
                if "pre-run" in m["meal_type"].lower():
                    # Place before workout
                    m_end = max(wake_min + 30, w_start - 15)
                    m_start = max(wake_min, m_end - 25)
                elif "post-run" in m["meal_type"].lower() or "breakfast" in m["meal_type"].lower():
                    # Place after workout
                    m_start = min(sleep_min - 30, w_end + 15)
                    m_end = m_start + 35
                else:
                    # Shift meal slightly
                    m_start = min(sleep_min - 30, w_end + 30)
                    m_end = m_start + 35

        m["start_time"] = minutes_to_time(m_start)
        m["end_time"] = minutes_to_time(m_end)
        m["event_type"] = "meal"
        all_events.append(m)

    # 3. Hydration Events
    for h in hydration_events:
        h_time = time_to_minutes(h["start_time"])
        # Ensure hydration is within wake and sleep
        h_time = max(wake_min, min(sleep_min - 15, h_time))
        h["start_time"] = minutes_to_time(h_time)
        h["end_time"] = minutes_to_time(h_time)
        h["event_type"] = "hydration"
        all_events.append(h)

    # 4. Recovery Events
    for r in recovery_events:
        r_start = time_to_minutes(r["start_time"])
        dur = int(r.get("duration_minutes", 15))
        r_end = r_start + dur
        if workout_event and "post-run" in r["title"].lower():
            # Align immediately with workout end
            w_end = time_to_minutes(workout_event["end_time"])
            r_start = w_end
            r_end = r_start + dur

        r["start_time"] = minutes_to_time(r_start)
        r["end_time"] = minutes_to_time(min(sleep_min, r_end))
        r["event_type"] = "recovery"
        all_events.append(r)

    # Sort all events chronologically by start_time, then priority
    priority_order = {"high": 0, "medium": 1, "low": 2}
    all_events.sort(
        key=lambda e: (
            time_to_minutes(e["start_time"]),
            priority_order.get(e.get("priority", "medium"), 1),
        )
    )

    return all_events
