from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any
from unittest.mock import patch

from fastapi.testclient import TestClient

from run_buddy.jobs.plan_run.persist_plan.save import save_plan
from run_buddy.jobs.ui.assemble_state.dashboard import assemble_dashboard
from run_buddy.jobs.ui.assemble_state.plan_detail import plan_detail
from run_buddy.jobs.ui.assemble_state.plans_list import plans_list
from run_buddy.jobs.ui.serve.app import create_app
from run_buddy.shared.config import Settings
from run_buddy.shared.db import Database
from run_buddy.shared.types import RunPlan


def _save_plan(db: Database, sample_plan: RunPlan) -> int:
    return save_plan(
        db,
        sample_plan,
        playlist_id="pl123",
        playlist_uri="spotify:playlist:pl123",
    )


def test_plans_list_and_detail(db: Database, sample_plan: RunPlan) -> None:
    plan_id = _save_plan(db, sample_plan)
    db.save_analysis(
        plan_id=plan_id,
        session_id=None,
        activity_id="act1",
        result={
            "metrics": {"zone2_pct": 72.5},
            "suggested_next_cadence_spm": 168,
        },
    )
    rows = plans_list(db)
    assert len(rows) == 1
    assert rows[0]["id"] == plan_id
    assert rows[0]["mode"] == "oscillation"
    assert rows[0]["track_count"] >= 1
    assert rows[0]["has_analysis"] is True
    assert rows[0]["target_cadences"]

    detail = plan_detail(db, plan_id)
    assert detail is not None
    assert detail["spotify_playlist_uri"] == "spotify:playlist:pl123"
    assert detail["timeline"]["mode"] == "oscillation"
    assert detail["analysis"]["suggested_next_cadence_spm"] == 168
    assert plan_detail(db, 99999) is None


def test_assemble_dashboard_health(
    tmp_settings: Settings, db: Database, sample_plan: RunPlan
) -> None:
    plan_id = _save_plan(db, sample_plan)
    session_id = db.create_session(
        plan_id=plan_id,
        goal="zone2",
        livetrack_url="https://livetrack.garmin.com/session/x/token/y",
        pid=os.getpid(),
        target_cadence=170,
        spotify_playlist_id="pl123",
    )
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    db.update_session(session_id, last_sample_at=now, last_adjust_at=now)
    db.add_sample(
        session_id,
        heart_rate_bpm=130,
        cadence_spm=168,
        pace_min_per_mi=9.1,
        speed_m_s=3.0,
        source="livetrack",
    )
    db.add_sample(
        session_id,
        heart_rate_bpm=132,
        cadence_spm=169,
        pace_min_per_mi=9.0,
        speed_m_s=3.0,
        source="livetrack",
    )
    db.add_decision(
        session_id,
        reason="hold",
        target_cadence_spm=170,
        uris=["spotify:track:a"],
    )

    fake_spotify = {
        "connected": True,
        "is_playing": True,
        "device": {"name": "iPhone", "type": "Smartphone", "id": "d1"},
        "track": {
            "uri": "spotify:track:a",
            "title": "A",
            "artist": "Artist",
            "bpm": 168.0,
        },
        "queue": [
            {
                "uri": "spotify:track:c",
                "title": "C",
                "artist": "Artist",
                "bpm": 176.0,
            }
        ],
        "error": None,
    }
    with patch(
        "run_buddy.jobs.ui.assemble_state.dashboard._spotify_snapshot",
        return_value=fake_spotify,
    ):
        dash = assemble_dashboard(tmp_settings)

    assert dash["health"]["session"] == "running"
    assert dash["health"]["livetrack"] == "connected"
    assert dash["health"]["spotify"] == "connected"
    assert dash["heart"]["bpm"] == 132
    assert dash["heart"]["zone"] == "in"
    assert len(dash["heart"]["sparkline"]) == 2
    assert dash["spotify"]["track"]["title"] == "A"
    assert dash["control"]["current_target_cadence"] == 170
    assert dash["control"]["last_decision_reason"] == "hold"


def test_api_endpoints(
    tmp_settings: Settings, db: Database, sample_plan: RunPlan
) -> None:
    plan_id = _save_plan(db, sample_plan)
    app = create_app(tmp_settings)
    client = TestClient(app)

    plans = client.get("/api/plans").json()
    assert plans["plans"][0]["id"] == plan_id

    detail = client.get(f"/api/plans/{plan_id}").json()
    assert detail["id"] == plan_id
    assert "segments" in detail["timeline"]

    missing = client.get("/api/plans/99999")
    assert missing.status_code == 404

    with patch(
        "run_buddy.jobs.ui.assemble_state.dashboard._spotify_snapshot",
        return_value={
            "connected": False,
            "is_playing": False,
            "device": None,
            "track": None,
            "queue": [],
            "error": "not-authorized",
        },
    ):
        dash = client.get("/api/dashboard").json()
    assert "health" in dash
    assert dash["health"]["spotify"] == "disconnected"

    stop = client.post("/api/session/stop").json()
    assert stop["stopped"] is False

    home = client.get("/")
    assert home.status_code == 200
    assert "run-buddy" in home.text
    assert client.get("/plans").status_code == 200
    assert client.get(f"/plans/{plan_id}").status_code == 200
    assert client.get("/static/styles.css").status_code == 200


def test_start_plan_action_uses_spawn(
    tmp_settings: Settings, db: Database, sample_plan: RunPlan
) -> None:
    plan_id = _save_plan(db, sample_plan)
    app = create_app(tmp_settings)
    client = TestClient(app)

    fake: dict[str, Any] = {
        "active": True,
        "session_id": 7,
        "already_running": False,
        "plan_id": plan_id,
    }
    with patch(
        "run_buddy.jobs.ui.actions.start_plan.spawn_session",
        return_value=fake,
    ) as spawn:
        res = client.post(
            f"/api/plans/{plan_id}/run",
            json={
                "livetrack_url": "https://livetrack.garmin.com/session/x/token/y",
                "minutes": 40,
            },
        )
    assert res.status_code == 200
    body = res.json()
    assert body["session_id"] == 7
    spawn.assert_called_once()
    kwargs = spawn.call_args.kwargs
    assert kwargs["plan_id"] == plan_id
    assert kwargs["minutes"] == 40
    assert "livetrack.garmin.com" in kwargs["livetrack_url"]
