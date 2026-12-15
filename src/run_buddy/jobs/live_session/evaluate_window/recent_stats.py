from __future__ import annotations

from statistics import mean
from typing import Any


def recent_stats(samples: list[Any]) -> dict[str, float | None]:
    hrs = [float(s["heart_rate_bpm"]) for s in samples if s["heart_rate_bpm"] is not None]
    cads = [float(s["cadence_spm"]) for s in samples if s["cadence_spm"] is not None]
    paces = [
        float(s["pace_min_per_mi"]) for s in samples if s["pace_min_per_mi"] is not None
    ]
    return {
        "mean_hr": mean(hrs) if hrs else None,
        "mean_cadence": mean(cads) if cads else None,
        "mean_pace": mean(paces) if paces else None,
        "n": float(len(samples)),
    }
