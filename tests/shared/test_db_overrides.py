from __future__ import annotations

from run_buddy.shared.db import Database


def test_bpm_override(seed_db: Database) -> None:
    seed_db.set_bpm_override("spotify:track:a", 171)
    assert seed_db.effective_bpm("spotify:track:a") == 171
    counts = seed_db.track_counts()
    assert counts["with_bpm"] >= 1
