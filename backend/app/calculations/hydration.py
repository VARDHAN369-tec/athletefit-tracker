from __future__ import annotations

def calculate_hydration_target_ml(
    weight_kg: float,
    run_minutes: float = 0.0,
    average_rpe: float = 0.0,
    ambient_temp_c: float | None = None,
) -> int:
    """Calculate daily hydration target in ml based on athlete body weight and running workload."""
    base_ml = weight_kg * 35.0  # 35 ml/kg baseline
    sweat_ml = run_minutes * (8.0 + max(0.0, average_rpe - 5.0) * 1.5)
    
    # Optional heat adjustment if temperature is entered (>25°C adds 15 ml per degree)
    heat_ml = max(0.0, (ambient_temp_c - 25.0) * 15.0) if ambient_temp_c is not None else 0.0

    total_target = max(1800.0, base_ml + sweat_ml + heat_ml)
    return int(round(total_target))

def calculate_hydration_status(consumed_ml: float, target_ml: float) -> dict:
    """Calculate consumed, target, remaining ml, percentage, and textual status."""
    remaining_ml = max(0.0, target_ml - consumed_ml)
    pct = round(min(100.0, (consumed_ml / target_ml * 100.0) if target_ml > 0 else 0.0), 1)

    if pct >= 90.0:
        status = "Target reached"
    elif pct >= 60.0:
        status = "On track"
    else:
        status = "Needs attention"

    return {
        "consumed_ml": round(consumed_ml, 1),
        "target_ml": round(target_ml, 1),
        "remaining_ml": round(remaining_ml, 1),
        "percentage": pct,
        "status": status,
    }
