from __future__ import annotations

from statistics import mean
from typing import Any

from run_buddy.shared.config import ZONE2_MAX, ZONE2_MIN
from run_buddy.shared.types import AlignedRow


def _mean(values: list[float]) -> float | None:
    return mean(values) if values else None


def estimate_response(rows: list[AlignedRow]) -> dict[str, Any]:
    steady: dict[str, dict[str, Any]] = {}
    for phase in ("low", "high", "steady", "warm_up", "cool_down"):
        phase_rows = [r for r in rows if r.phase == phase]
        if not phase_rows:
            continue
        tail = phase_rows[int(len(phase_rows) * 0.7) :]
        hrs = [r.heart_rate_bpm for r in tail if r.heart_rate_bpm is not None]
        cads = [r.actual_cadence_spm for r in tail if r.actual_cadence_spm is not None]
        steady[phase] = {
            "mean_hr": _mean([float(x) for x in hrs]),
            "mean_cadence": _mean([float(x) for x in cads]),
            "n": len(tail),
            "in_zone2_pct": (
                100.0
                * sum(1 for x in hrs if ZONE2_MIN <= float(x) <= ZONE2_MAX)
                / len(hrs)
                if hrs
                else None
            ),
        }

    steps: list[dict[str, Any]] = []
    for i in range(1, len(rows)):
        prev, curr = rows[i - 1], rows[i]
        if prev.phase == curr.phase:
            continue
        if curr.phase not in {"low", "high", "steady"}:
            continue
        window = [r for r in rows if r.t_seconds >= curr.t_seconds]
        phase_window: list[AlignedRow] = []
        for r in window:
            if r.phase != curr.phase or r.cycle_index != curr.cycle_index:
                if phase_window:
                    break
                continue
            phase_window.append(r)
        if len(phase_window) < 5:
            continue
        hr_before = prev.heart_rate_bpm
        hr_series = [
            (r.t_seconds - curr.t_seconds, r.heart_rate_bpm)
            for r in phase_window
            if r.heart_rate_bpm is not None
        ]
        if hr_before is None or not hr_series:
            continue
        steady_hr = _mean([float(hr) for _, hr in hr_series[int(len(hr_series) * 0.7) :]])
        if steady_hr is None:
            continue
        delta = steady_hr - float(hr_before)
        threshold = float(hr_before) + 0.63 * delta
        lag = None
        if abs(delta) > 0.5:
            for t, hr in hr_series:
                if delta > 0 and hr >= threshold:
                    lag = t
                    break
                if delta < 0 and hr <= threshold:
                    lag = t
                    break
        band = max(0.25, 0.1 * abs(delta))
        settle = None
        for idx in range(len(hr_series)):
            rest = hr_series[idx:]
            if all(abs(float(hr) - steady_hr) <= band for _, hr in rest):
                settle = rest[0][0]
                break
        steps.append(
            {
                "from_phase": prev.phase,
                "to_phase": curr.phase,
                "cycle_index": curr.cycle_index,
                "step_at_seconds": curr.t_seconds,
                "target_delta_spm": (
                    None
                    if curr.target_cadence_spm is None or prev.target_cadence_spm is None
                    else curr.target_cadence_spm - prev.target_cadence_spm
                ),
                "hr_lag_seconds": lag,
                "settling_time_seconds": settle,
                "steady_state_hr": steady_hr,
            }
        )

    all_hr = [r.heart_rate_bpm for r in rows if r.heart_rate_bpm is not None]
    in_zone = [
        hr for hr in all_hr if ZONE2_MIN <= float(hr) <= ZONE2_MAX
    ]
    return {
        "steady_state_by_phase": steady,
        "steps": steps,
        "zone2_pct": (100.0 * len(in_zone) / len(all_hr)) if all_hr else None,
        "sample_count": len(rows),
    }
