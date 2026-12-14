from __future__ import annotations

from run_buddy.shared.garmin_personal import parse_fit_records
from run_buddy.shared.types import ActivitySample


def parse_fit(fit_bytes: bytes, *, cadence_is_per_foot: bool = False) -> list[ActivitySample]:
    return parse_fit_records(fit_bytes, cadence_is_per_foot=cadence_is_per_foot)
