from __future__ import annotations

from run_buddy.shared.types import ScheduleStep


def build_steady_schedule(target_cadence: float, duration_seconds: float) -> list[ScheduleStep]:
    return [
        ScheduleStep(
            phase="steady",
            cycle_index=None,
            target_cadence_spm=target_cadence,
            t_start_seconds=0.0,
            t_end_seconds=duration_seconds,
        )
    ]
