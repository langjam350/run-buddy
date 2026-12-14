from __future__ import annotations

import json
from typing import Any

from run_buddy.shared.db import Database


def plans_list(db: Database, limit: int = 50) -> list[dict[str, Any]]:
    rows = db.list_plans(limit=limit)
    out: list[dict[str, Any]] = []
    for row in rows:
        timeline = json.loads(row["timeline_json"] or "{}")
        segments = timeline.get("segments") or []
        targets = sorted(
            {
                float(s.get("target_cadence_spm"))
                for s in segments
                if s.get("target_cadence_spm") is not None
            }
        )
        analysis = db.analysis_for_plan(int(row["id"]))
        out.append(
            {
                "id": row["id"],
                "created_at": row["created_at"],
                "mode": row["mode"],
                "goal_label": row["goal_label"],
                "target_cadence_spm": timeline.get("target_cadence_spm"),
                "target_cadences": targets,
                "total_duration_min": round(
                    float(timeline.get("total_duration_ms") or 0) / 60000.0, 1
                ),
                "track_count": len(timeline.get("track_uris") or []),
                "segment_count": len(segments),
                "spotify_playlist_id": row["spotify_playlist_id"],
                "spotify_playlist_uri": row["spotify_playlist_uri"],
                "has_analysis": analysis is not None,
                "analysis_id": analysis["id"] if analysis else None,
            }
        )
    return out
