from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from run_buddy.jobs.live_session.run import session_status
from run_buddy.shared.config import ZONE2_MAX, ZONE2_MIN, Settings
from run_buddy.shared.db import Database
from run_buddy.shared.spotify import SpotifyClient


def _parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _seconds_since(value: str | None) -> float | None:
    dt = _parse_iso(value)
    if dt is None:
        return None
    now = datetime.now(timezone.utc)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return max(0.0, (now - dt).total_seconds())


def _zone_label(hr: float | None) -> str:
    if hr is None:
        return "unknown"
    if hr < ZONE2_MIN:
        return "below"
    if hr > ZONE2_MAX:
        return "above"
    return "in"


def _spotify_snapshot(settings: Settings, db: Database) -> dict[str, Any]:
    client = SpotifyClient(settings)
    out: dict[str, Any] = {
        "connected": False,
        "is_playing": False,
        "device": None,
        "track": None,
        "queue": [],
        "error": None,
    }
    try:
        if not client.has_tokens():
            out["error"] = "not-authorized"
            return out
        out["connected"] = True
        state = client.playback_state()
        if state:
            device = state.get("device") or {}
            out["is_playing"] = bool(state.get("is_playing"))
            out["device"] = {
                "name": device.get("name"),
                "type": device.get("type"),
                "id": device.get("id"),
            }
            item = state.get("item") or {}
            uri = item.get("uri")
            track_row = db.get_track(uri) if uri else None
            artists = ", ".join(a.get("name", "") for a in item.get("artists", []))
            out["track"] = {
                "uri": uri,
                "title": item.get("name"),
                "artist": artists,
                "bpm": (
                    float(track_row["effective_bpm"])
                    if track_row and track_row["effective_bpm"] is not None
                    else None
                ),
            }
        queue = client.queue() or {}
        upcoming = []
        for item in (queue.get("queue") or [])[:5]:
            uri = item.get("uri")
            track_row = db.get_track(uri) if uri else None
            artists = ", ".join(a.get("name", "") for a in item.get("artists", []))
            upcoming.append(
                {
                    "uri": uri,
                    "title": item.get("name"),
                    "artist": artists,
                    "bpm": (
                        float(track_row["effective_bpm"])
                        if track_row and track_row["effective_bpm"] is not None
                        else None
                    ),
                }
            )
        out["queue"] = upcoming
    except Exception as exc:
        out["error"] = str(exc)
    return out


def assemble_dashboard(settings: Settings) -> dict[str, Any]:
    db = Database(settings.db_path)
    status = session_status(settings)
    session_id = status.get("session_id")
    samples = db.recent_samples(int(session_id), limit=40) if session_id else []
    samples = list(reversed(samples))
    latest = samples[-1] if samples else None
    hr = float(latest["heart_rate_bpm"]) if latest and latest["heart_rate_bpm"] is not None else None
    cadence = (
        float(latest["cadence_spm"]) if latest and latest["cadence_spm"] is not None else None
    )
    pace = (
        float(latest["pace_min_per_mi"])
        if latest and latest["pace_min_per_mi"] is not None
        else None
    )
    sparkline = [
        float(s["heart_rate_bpm"])
        for s in samples
        if s["heart_rate_bpm"] is not None
    ]
    age = _seconds_since(status.get("last_sample_at"))
    livetrack_state = "idle"
    if status.get("active"):
        if not status.get("livetrack_url"):
            livetrack_state = "no-url"
        elif age is None:
            livetrack_state = "waiting"
        elif age > max(120, settings.poll_seconds * 2.5):
            livetrack_state = "stale"
        else:
            livetrack_state = "connected"

    decision = db.latest_decision(int(session_id)) if session_id else None
    spotify = _spotify_snapshot(settings, db)
    if not spotify.get("connected"):
        spotify_health = "disconnected"
    elif spotify.get("error"):
        spotify_health = "error"
    elif not spotify.get("device") or not spotify["device"].get("name"):
        spotify_health = "no-device"
    else:
        spotify_health = "connected"

    return {
        "session": status,
        "health": {
            "session": "running" if status.get("active") else status.get("status", "idle"),
            "livetrack": livetrack_state,
            "spotify": spotify_health,
        },
        "heart": {
            "bpm": hr,
            "zone": _zone_label(hr),
            "zone2_min": ZONE2_MIN,
            "zone2_max": ZONE2_MAX,
            "cadence_spm": cadence,
            "pace_min_per_mi": pace,
            "sample_age_seconds": age,
            "sparkline": sparkline[-30:],
            "warning": status.get("last_warning"),
        },
        "spotify": spotify,
        "control": {
            "current_target_cadence": status.get("current_target_cadence"),
            "last_adjust_at": status.get("last_adjust_at"),
            "last_decision_reason": decision["reason"] if decision else None,
            "last_decision_uris": (
                json_loads_list(decision["uris_json"]) if decision else []
            ),
        },
    }


def json_loads_list(raw: str | None) -> list[Any]:
    if not raw:
        return []
    import json

    try:
        value = json.loads(raw)
        return value if isinstance(value, list) else []
    except json.JSONDecodeError:
        return []
