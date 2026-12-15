from __future__ import annotations

import json
from typing import Any

from run_buddy.shared.db import Database


def plan_detail(db: Database, plan_id: int) -> dict[str, Any] | None:
    row = db.get_plan(plan_id)
    if row is None:
        return None
    timeline = json.loads(row["timeline_json"] or "{}")
    analysis = db.analysis_for_plan(plan_id)
    sessions = [
        {
            "id": s["id"],
            "status": s["status"],
            "started_at": s["started_at"],
            "ended_at": s["ended_at"],
            "goal": s["goal"],
            "current_target_cadence": s["current_target_cadence"],
        }
        for s in db.list_sessions(limit=50)
        if s["plan_id"] == plan_id
    ]
    result = None
    if analysis is not None:
        result = json.loads(analysis["result_json"] or "{}")
    return {
        "id": row["id"],
        "created_at": row["created_at"],
        "mode": row["mode"],
        "goal_label": row["goal_label"],
        "spotify_playlist_id": row["spotify_playlist_id"],
        "spotify_playlist_uri": row["spotify_playlist_uri"],
        "timeline": timeline,
        "sessions": sessions,
        "analysis": result,
    }
