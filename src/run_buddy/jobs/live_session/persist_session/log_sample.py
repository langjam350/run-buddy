from __future__ import annotations

from typing import Any

from run_buddy.shared.db import Database, utc_now
from run_buddy.shared.types import LivePoint


def log_sample(
    db: Database,
    session_id: int,
    point: LivePoint | None,
    *,
    source: str,
    warning: str | None = None,
) -> None:
    if point is None:
        db.update_session(session_id, last_warning=warning or "no-live-point")
        return
    db.add_sample(
        session_id,
        heart_rate_bpm=point.heart_rate_bpm,
        cadence_spm=point.cadence_spm,
        pace_min_per_mi=point.pace_min_per_mi,
        speed_m_s=point.speed_m_s,
        source=source,
        raw={"datetime": point.datetime_iso},
    )
    db.update_session(
        session_id,
        last_sample_at=utc_now(),
        last_warning=warning,
    )


def log_decision(
    db: Database,
    session_id: int,
    *,
    reason: str,
    target_cadence: float,
    uris: list[str],
    detail: dict[str, Any] | None = None,
) -> None:
    db.add_decision(
        session_id,
        reason=reason,
        target_cadence_spm=target_cadence,
        uris=uris,
        detail=detail,
    )
    db.update_session(
        session_id,
        last_adjust_at=utc_now(),
        current_target_cadence=target_cadence,
    )
