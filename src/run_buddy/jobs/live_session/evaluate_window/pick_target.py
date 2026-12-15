from __future__ import annotations

from run_buddy.shared.config import ZONE2_MAX, ZONE2_MIN
from run_buddy.shared.types import RunPlan


def clamp(value: float, low: float = 150.0, high: float = 190.0) -> float:
    return min(high, max(low, value))


def schedule_target_at(plan: RunPlan | None, elapsed_seconds: float, fallback: float) -> float:
    if plan is None:
        return fallback
    for segment in plan.segments:
        if segment.t_start_seconds <= elapsed_seconds < segment.t_end_seconds:
            return float(segment.target_cadence_spm)
    if plan.segments:
        return float(plan.segments[-1].target_cadence_spm)
    return fallback


def pick_target(
    *,
    current_target: float,
    mean_hr: float | None,
    plan: RunPlan | None,
    elapsed_seconds: float,
    goal: str,
    step: float = 2.0,
) -> tuple[float, str]:
    if plan and plan.mode == "oscillation":
        target = schedule_target_at(plan, elapsed_seconds, current_target)
        return target, "oscillation-schedule"

    if mean_hr is None:
        return current_target, "hold-no-hr"

    target = current_target
    reason = "hold"
    # Business rule: nudge cadence down when HR is above Zone 2 ceiling, up when below floor.
    if mean_hr > ZONE2_MAX:
        target = clamp(current_target - step)
        reason = "hr-high"
    elif mean_hr < ZONE2_MIN and goal.lower().startswith("zone2"):
        target = clamp(current_target + step)
        reason = "hr-low"
    return target, reason
