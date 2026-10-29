from __future__ import annotations
from datetime import date, timedelta
from typing import Iterable, Any

def calculate_pace(duration_minutes: float | None, distance_km: float | None) -> float | None:
    """Calculate running pace in minutes per kilometer. Returns None if distance is zero or missing."""
    if not duration_minutes or not distance_km or distance_km <= 0:
        return None
    return round(float(duration_minutes) / float(distance_km), 2)

def calculate_speed(duration_minutes: float | None, distance_km: float | None) -> float | None:
    """Calculate running speed in km/h. Returns None if duration or distance is zero or missing."""
    if not duration_minutes or not distance_km or duration_minutes <= 0 or distance_km <= 0:
        return None
    hours = float(duration_minutes) / 60.0
    return round(float(distance_km) / hours, 2)

def calculate_training_load(duration_minutes: float, rpe: int) -> float:
    """Training load = duration in minutes × RPE."""
    return round(float(duration_minutes) * float(rpe), 2)

def running_metrics(activities: Iterable[Any]) -> dict:
    """Aggregate total duration, distance, training load, average pace and speed from activities."""
    rows = list(activities)
    duration = sum(float(x.duration_minutes or 0) for x in rows)
    distance = sum(float(x.distance_km or 0) for x in rows)
    load = sum(float(x.duration_minutes or 0) * float(x.rpe or 0) for x in rows)
    
    avg_pace = round(duration / distance, 2) if distance > 0 else None
    avg_speed = round(distance / (duration / 60.0), 2) if duration > 0 and distance > 0 else None

    return {
        "count": len(rows),
        "duration_minutes": round(duration, 2),
        "distance_km": round(distance, 2),
        "training_load": round(load, 2),
        "average_pace_min_per_km": avg_pace,
        "average_speed_kmh": avg_speed,
    }

def running_volume_trends(activities: list[Any], as_of: date) -> dict:
    """Calculate 7-day, 14-day, and 28-day distance volume and training loads."""
    d7 = as_of - timedelta(days=6)
    d14 = as_of - timedelta(days=13)
    d28 = as_of - timedelta(days=27)

    dist_7 = sum(float(a.distance_km or 0) for a in activities if a.date >= d7)
    load_7 = sum(float(a.duration_minutes or 0) * float(a.rpe or 0) for a in activities if a.date >= d7)

    dist_14 = sum(float(a.distance_km or 0) for a in activities if a.date >= d14)
    load_14 = sum(float(a.duration_minutes or 0) * float(a.rpe or 0) for a in activities if a.date >= d14)

    dist_28 = sum(float(a.distance_km or 0) for a in activities if a.date >= d28)
    load_28 = sum(float(a.duration_minutes or 0) * float(a.rpe or 0) for a in activities if a.date >= d28)

    return {
        "volume_7d_km": round(dist_7, 2),
        "training_load_7d": round(load_7, 2),
        "volume_14d_km": round(dist_14, 2),
        "training_load_14d": round(load_14, 2),
        "volume_28d_km": round(dist_28, 2),
        "training_load_28d": round(load_28, 2),
    }
