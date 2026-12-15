from __future__ import annotations

import json
from typing import Any

from run_buddy.jobs.analyze_run.align.join_plan import align_plan_to_activity
from run_buddy.jobs.analyze_run.estimate_response.metrics import estimate_response
from run_buddy.jobs.analyze_run.fetch_activity.download_fit import download_fit
from run_buddy.jobs.analyze_run.fetch_activity.parse_fit import parse_fit
from run_buddy.jobs.analyze_run.suggest_next.cadence import suggest_next_cadence
from run_buddy.shared.config import Settings
from run_buddy.shared.db import Database
from run_buddy.shared.garmin_personal import GarminPersonalClient
from run_buddy.shared.types import ActivitySample, RunPlan


def _samples_from_session(db: Database, session_id: int) -> list[ActivitySample]:
    rows = list(reversed(db.recent_samples(session_id, limit=100000)))
    if not rows:
        return []
    start = rows[0]["sampled_at"]
    samples: list[ActivitySample] = []
    for idx, row in enumerate(rows):
        samples.append(
            ActivitySample(
                t_seconds=float(idx),
                heart_rate_bpm=row["heart_rate_bpm"],
                cadence_spm=row["cadence_spm"],
                pace_min_per_mi=row["pace_min_per_mi"],
                speed_m_s=row["speed_m_s"],
            )
        )
    _ = start
    return samples


def run_analyze(
    settings: Settings,
    *,
    activity_id: str | None = None,
    plan_id: int | None = None,
    session_id: int | None = None,
    use_session_samples: bool = False,
) -> dict[str, Any]:
    db = Database(settings.db_path)
    plan_row = db.get_plan(plan_id) if plan_id else db.latest_plan()
    if plan_row is None:
        raise SystemExit("No plan found. Run: run-buddy plan ...")
    plan = RunPlan.from_dict(json.loads(plan_row["timeline_json"]))
    plan_id = int(plan_row["id"])

    samples: list[ActivitySample]
    resolved_activity_id = activity_id
    if use_session_samples:
        session = db.get_session(session_id) if session_id else None
        if session is None:
            with db.connect() as conn:
                session = conn.execute(
                    "SELECT * FROM sessions ORDER BY id DESC LIMIT 1"
                ).fetchone()
        if session is None:
            raise SystemExit("No session samples available")
        session_id = int(session["id"])
        samples = _samples_from_session(db, session_id)
    else:
        client = GarminPersonalClient(settings.garmin_personal_api_key)
        resolved_activity_id, fit_bytes = download_fit(client, activity_id)
        samples = parse_fit(fit_bytes)

    rows = align_plan_to_activity(plan, samples)
    metrics = estimate_response(rows)
    steady = metrics.get("steady_state_by_phase") or {}
    focus = steady.get("steady") or steady.get("high") or steady.get("low") or {}
    suggestion = suggest_next_cadence(
        plan.target_cadence_spm,
        focus.get("mean_hr"),
    )
    result = {
        "plan_id": plan_id,
        "activity_id": resolved_activity_id,
        "session_id": session_id,
        "metrics": metrics,
        "suggested_next_cadence_spm": suggestion,
    }
    analysis_id = db.save_analysis(
        plan_id=plan_id,
        session_id=session_id,
        activity_id=resolved_activity_id,
        result=result,
    )
    result["analysis_id"] = analysis_id
    return result
