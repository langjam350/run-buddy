from __future__ import annotations

from typing import Any

from run_buddy.jobs.live_session.run import stop_session
from run_buddy.shared.config import Settings


def stop_active_session(settings: Settings) -> dict[str, Any]:
    return stop_session(settings)
