from __future__ import annotations

import json
import os
import signal
import time
from pathlib import Path
from typing import Any

from run_buddy.jobs.live_session.adjust_queue.apply_playlist import apply_upcoming
from run_buddy.jobs.live_session.adjust_queue.select_upcoming import select_upcoming
from run_buddy.jobs.live_session.evaluate_window.pick_target import pick_target
from run_buddy.jobs.live_session.evaluate_window.recent_stats import recent_stats
from run_buddy.jobs.live_session.persist_session.log_sample import log_decision, log_sample
from run_buddy.jobs.live_session.poll_livetrack.fetch_points import fetch_latest
from run_buddy.jobs.live_session.poll_livetrack.parse_url import parse_url
from run_buddy.jobs.plan_run.run import run_plan
from run_buddy.shared.config import Settings
from run_buddy.shared.db import Database, TrackRow, utc_now
from run_buddy.shared.spotify import SpotifyClient
from run_buddy.shared.types import LibraryTrack, RunPlan


def _library(db: Database) -> list[LibraryTrack]:
    rows: list[TrackRow] = db.list_tracks_with_bpm()
    return [
        LibraryTrack(
            spotify_uri=r.spotify_uri,
            title=r.title,
            artist=r.artist,
            bpm=float(r.bpm or 0),
            duration_ms=int(r.duration_ms or 210_000),
            half_time_ok=bool(r.half_time_ok),
            double_time_ok=bool(r.double_time_ok),
            verified=bool(r.verified),
        )
        for r in rows
        if r.bpm is not None
    ]


def _load_plan(db: Database, plan_id: int | None) -> RunPlan | None:
    if plan_id is None:
        return None
    row = db.get_plan(plan_id)
    if row is None:
        return None
    return RunPlan.from_dict(json.loads(row["timeline_json"]))


def _write_pid(path: Path, pid: int) -> None:
    path.write_text(str(pid))


def _clear_pid(path: Path) -> None:
    if path.exists():
        path.unlink()


def _pid_alive(pid: int | None) -> bool:
    if not pid:
        return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def session_status(settings: Settings) -> dict[str, Any]:
    db = Database(settings.db_path)
    row = db.active_session()
    if row is None:
        return {"active": False, "status": "idle"}
    pid = row["pid"]
    alive = _pid_alive(pid)
    return {
        "active": alive and row["status"] == "running",
        "status": row["status"] if alive else "stale",
        "session_id": row["id"],
        "plan_id": row["plan_id"],
        "goal": row["goal"],
        "pid": pid,
        "started_at": row["started_at"],
        "last_sample_at": row["last_sample_at"],
        "last_adjust_at": row["last_adjust_at"],
        "last_warning": row["last_warning"],
        "current_target_cadence": row["current_target_cadence"],
        "livetrack_url": row["livetrack_url"],
    }


def stop_session(settings: Settings) -> dict[str, Any]:
    db = Database(settings.db_path)
    row = db.active_session()
    if row is None:
        _clear_pid(settings.pid_path)
        return {"stopped": False, "reason": "no-active-session"}
    pid = row["pid"]
    if pid and _pid_alive(pid) and pid != os.getpid():
        os.kill(pid, signal.SIGTERM)
        for _ in range(20):
            if not _pid_alive(pid):
                break
            time.sleep(0.1)
    db.update_session(row["id"], status="stopped", ended_at=utc_now())
    _clear_pid(settings.pid_path)
    return {"stopped": True, "session_id": row["id"], "pid": pid}


def run_live_session(
    settings: Settings,
    *,
    goal: str = "zone2",
    livetrack_url: str | None = None,
    minutes: float | None = None,
    mode: str = "steady",
    cadence: int | None = None,
    pace: str | None = None,
    poll_seconds: int | None = None,
    adjust_seconds: int | None = None,
    plan_id: int | None = None,
) -> dict[str, Any]:
    db = Database(settings.db_path)
    if db.active_session() is not None:
        raise SystemExit("A session is already running. Use: run-buddy stop")

    if plan_id is None:
        planned = run_plan(
            settings,
            goal=goal,
            cadence=cadence,
            pace=pace,
            mode=mode,
            minutes=minutes or 45.0,
            push_playlist=True,
        )
        plan_id = int(planned["plan_id"])
        playlist_id = planned.get("playlist_id")
        target = planned.get("target_cadence_spm")
    else:
        row = db.get_plan(plan_id)
        if row is None:
            raise SystemExit(f"Unknown plan_id {plan_id}")
        playlist_id = row["spotify_playlist_id"]
        timeline = json.loads(row["timeline_json"])
        target = timeline.get("target_cadence_spm") or settings.default_cadence

    plan = _load_plan(db, plan_id)
    livetrack = livetrack_url or os.getenv("RUN_BUDDY_LIVETRACK_URL", "").strip() or None
    session_id = db.create_session(
        plan_id=plan_id,
        goal=goal,
        livetrack_url=livetrack,
        pid=os.getpid(),
        target_cadence=float(target) if target is not None else None,
        spotify_playlist_id=playlist_id,
        meta={
            "poll_seconds": poll_seconds or settings.poll_seconds,
            "adjust_seconds": adjust_seconds or settings.adjust_seconds,
            "minutes": minutes,
        },
    )
    _write_pid(settings.pid_path, os.getpid())

    stop_flags = {"stop": False}

    def _handle_stop(signum: int, frame: Any) -> None:
        stop_flags["stop"] = True

    signal.signal(signal.SIGINT, _handle_stop)
    signal.signal(signal.SIGTERM, _handle_stop)

    poll_s = poll_seconds or settings.poll_seconds
    adjust_s = adjust_seconds or settings.adjust_seconds
    deadline = time.time() + (minutes * 60) if minutes else None
    started = time.time()
    last_adjust = 0.0
    begin = None
    lt_session = lt_token = None
    if livetrack:
        try:
            lt_session, lt_token = parse_url(livetrack)
        except Exception as exc:
            db.update_session(session_id, last_warning=f"bad-livetrack-url:{exc}")

    spotify = SpotifyClient(settings)
    tracks = _library(db)
    current_target = float(target or settings.default_cadence)

    print(
        f"Session {session_id} started (pid={os.getpid()}). "
        f"Polling every {poll_s}s; adjusting every {adjust_s}s."
    )

    while not stop_flags["stop"]:
        if deadline and time.time() >= deadline:
            break
        warning = None
        point = None
        ended = False
        if lt_session and lt_token:
            try:
                point, ended, _data = fetch_latest(lt_session, lt_token, begin=begin)
                if point and point.datetime_iso:
                    begin = point.datetime_iso
            except Exception as exc:
                warning = f"livetrack-error:{exc}"
                point = None
        else:
            warning = "no-livetrack; playing planned playlist"

        try:
            log_sample(db, session_id, point, source="livetrack", warning=warning)
        except Exception:
            pass

        if warning:
            print(f"warning: {warning}")

        now = time.time()
        if now - last_adjust >= adjust_s:
            samples = db.recent_samples(session_id, limit=max(3, adjust_s // max(poll_s, 1)))
            stats = recent_stats(samples)
            elapsed = now - started
            current_target, reason = pick_target(
                current_target=current_target,
                mean_hr=stats["mean_hr"],
                plan=plan,
                elapsed_seconds=elapsed,
                goal=goal,
            )
            uris = select_upcoming(tracks, current_target, exclude=set())
            try:
                if playlist_id and uris:
                    apply_upcoming(spotify, playlist_id, uris)
            except Exception as exc:
                db.update_session(session_id, last_warning=f"spotify-adjust:{exc}")
                print(f"warning: spotify-adjust:{exc}")
            else:
                log_decision(
                    db,
                    session_id,
                    reason=reason,
                    target_cadence=current_target,
                    uris=uris,
                    detail={"stats": stats},
                )
                print(
                    f"adjust: target={current_target:.0f} reason={reason} "
                    f"hr={stats['mean_hr']} tracks={len(uris)}"
                )
            last_adjust = now

        if ended:
            print("LiveTrack session ended.")
            break
        time.sleep(poll_s)

    db.update_session(session_id, status="stopped", ended_at=utc_now())
    _clear_pid(settings.pid_path)
    return {"session_id": session_id, "status": "stopped"}
