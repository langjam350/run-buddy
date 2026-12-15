from __future__ import annotations

from typing import Any

from run_buddy.shared.livetrack import fetch_session_and_points, latest_point, session_ended
from run_buddy.shared.types import LivePoint


def fetch_latest(
    session_id: str,
    token: str,
    begin: str | None = None,
) -> tuple[LivePoint | None, bool, dict[str, Any]]:
    data = fetch_session_and_points(session_id, token, begin=begin)
    return latest_point(data), session_ended(data), data
