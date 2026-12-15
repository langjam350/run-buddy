from __future__ import annotations

import json
import os

from run_buddy.jobs.live_session.evaluate_window.pick_target import pick_target
from run_buddy.jobs.live_session.evaluate_window.recent_stats import recent_stats
from run_buddy.jobs.live_session.run import session_status, stop_session
from run_buddy.shared.config import Settings
from run_buddy.shared.db import Database
from run_buddy.shared.livetrack import parse_share_url


def test_parse_livetrack_url() -> None:
    sid, token = parse_share_url(
        "https://livetrack.garmin.com/session/abc-123/token/TOKENVALUE"
    )
    assert sid == "abc-123"
    assert token == "TOKENVALUE"


def test_pick_target_zone2() -> None:
    target, reason = pick_target(
        current_target=170,
        mean_hr=150,
        plan=None,
        elapsed_seconds=100,
        goal="zone2",
    )
    assert target == 168
    assert reason == "hr-high"


def test_recent_stats() -> None:
    samples = [
        {"heart_rate_bpm": 130, "cadence_spm": 170, "pace_min_per_mi": 9.1},
        {"heart_rate_bpm": 132, "cadence_spm": 172, "pace_min_per_mi": 9.2},
    ]
    stats = recent_stats(samples)
    assert stats["mean_hr"] == 131
    assert stats["mean_cadence"] == 171


def test_session_status_stop(tmp_settings: Settings, db: Database) -> None:
    plan_id = db.save_plan(
        mode="steady",
        goal_label="zone2",
        timeline={"mode": "steady", "goal_label": "zone2", "segments": [], "track_uris": [], "total_duration_ms": 0},
    )
    session_id = db.create_session(
        plan_id=plan_id,
        goal="zone2",
        livetrack_url=None,
        pid=os.getpid(),
        target_cadence=170,
        spotify_playlist_id=None,
    )
    status = session_status(tmp_settings)
    assert status["active"] is True
    assert status["session_id"] == session_id
    result = stop_session(tmp_settings)
    assert result["stopped"] is True
    status = session_status(tmp_settings)
    assert status["active"] is False
