from __future__ import annotations

import json
from typing import Any

from run_buddy.jobs.live_session.spawn_session import spawn_session
from run_buddy.shared.config import Settings
from run_buddy.shared.db import Database


def start_plan(
    settings: Settings,
    *,
    plan_id: int,
    livetrack_url: str | None,
    minutes: float | None,
) -> dict[str, Any]:
    db = Database(settings.db_path)
    plan = db.get_plan(plan_id)
    if plan is None:
        raise ValueError(f"Unknown plan_id {plan_id}")
    timeline = json.loads(plan["timeline_json"] or "{}")
    goal = plan["goal_label"] or settings.default_goal
    if goal.startswith("zone2"):
        goal = "zone2"
    mode = plan["mode"] or "steady"
    return spawn_session(
        settings,
        goal=goal,
        livetrack_url=livetrack_url,
        minutes=minutes,
        mode=mode,
        plan_id=plan_id,
        cadence=(
            int(timeline["target_cadence_spm"])
            if timeline.get("target_cadence_spm") is not None
            else None
        ),
    )
