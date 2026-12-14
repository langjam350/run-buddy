from __future__ import annotations

from run_buddy.shared.config import DEFAULT_CADENCE, ZONE2_MAX, ZONE2_MIN


def suggest_next_cadence(
    previous_target: float | None,
    steady_hr: float | None,
    *,
    step: float = 2.0,
) -> int:
    base = float(previous_target or DEFAULT_CADENCE)
    if steady_hr is None:
        return int(base)
    # Business rule: next plan cadence drops if steady HR was above Zone 2, rises if below.
    if steady_hr > ZONE2_MAX:
        base -= step
    elif steady_hr < ZONE2_MIN:
        base += step
    return int(min(190, max(150, round(base))))
