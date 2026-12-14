from __future__ import annotations

import math

from run_buddy.shared.config import (
    DEFAULT_CADENCE,
    HALF_MARATHON_PACE_MIN_PER_MI,
    ZONE2_MAX,
    ZONE2_MIN,
)


def parse_pace(pace: str) -> float:
    parts = pace.strip().split(":")
    if len(parts) != 2:
        raise ValueError("Pace must look like 9:09")
    return int(parts[0]) + int(parts[1]) / 60.0


def pace_to_cadence(pace_min_per_mi: float) -> int:
    ratio = HALF_MARATHON_PACE_MIN_PER_MI / pace_min_per_mi
    return int(min(190, max(150, round(DEFAULT_CADENCE * math.sqrt(ratio)))))


def resolve_target(
    *,
    goal: str,
    cadence: int | None = None,
    pace: str | None = None,
) -> tuple[str, float]:
    goal = goal.lower().strip()
    if cadence is not None:
        return f"cadence-{cadence}", float(cadence)
    if pace:
        value = pace_to_cadence(parse_pace(pace))
        return f"pace-{pace}", float(value)
    if goal in {"zone2", "z2"}:
        return f"zone2-{ZONE2_MIN}-{ZONE2_MAX}", float(DEFAULT_CADENCE)
    if goal.startswith("cadence:"):
        value = float(goal.split(":", 1)[1])
        return f"cadence-{int(value)}", value
    if goal.startswith("pace:"):
        p = goal.split(":", 1)[1]
        value = pace_to_cadence(parse_pace(p))
        return f"pace-{p}", float(value)
    raise ValueError(f"Unknown goal: {goal}")
