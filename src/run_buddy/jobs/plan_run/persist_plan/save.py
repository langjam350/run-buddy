from __future__ import annotations

from run_buddy.shared.db import Database
from run_buddy.shared.types import RunPlan


def save_plan(
    db: Database,
    plan: RunPlan,
    *,
    playlist_id: str | None = None,
    playlist_uri: str | None = None,
) -> int:
    return db.save_plan(
        mode=plan.mode,
        goal_label=plan.goal_label,
        timeline=plan.to_dict(),
        spotify_playlist_id=playlist_id,
        spotify_playlist_uri=playlist_uri,
    )
