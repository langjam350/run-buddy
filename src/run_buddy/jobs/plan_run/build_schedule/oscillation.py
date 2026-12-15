from __future__ import annotations

from run_buddy.shared.config import (
    DEFAULT_COOLDOWN_S,
    DEFAULT_OSC_CYCLES,
    DEFAULT_OSC_HIGH,
    DEFAULT_OSC_INTERVAL_S,
    DEFAULT_OSC_LOW,
    DEFAULT_WARMUP_S,
)
from run_buddy.shared.types import ScheduleStep


def build_oscillation_schedule(
    *,
    low: float = DEFAULT_OSC_LOW,
    high: float = DEFAULT_OSC_HIGH,
    interval_seconds: int = DEFAULT_OSC_INTERVAL_S,
    cycles: int = DEFAULT_OSC_CYCLES,
    warmup_seconds: int = DEFAULT_WARMUP_S,
    cooldown_seconds: int = DEFAULT_COOLDOWN_S,
    start_high: bool = False,
) -> list[ScheduleStep]:
    steps: list[ScheduleStep] = []
    t = 0.0
    mid = (low + high) / 2.0
    steps.append(
        ScheduleStep("warm_up", None, mid, t, t + warmup_seconds)
    )
    t += warmup_seconds
    for cycle in range(cycles):
        first = ("high", high) if start_high else ("low", low)
        second = ("low", low) if start_high else ("high", high)
        for phase, cadence in (first, second):
            steps.append(
                ScheduleStep(phase, cycle, cadence, t, t + interval_seconds)
            )
            t += interval_seconds
    steps.append(
        ScheduleStep("cool_down", None, mid, t, t + cooldown_seconds)
    )
    return steps
