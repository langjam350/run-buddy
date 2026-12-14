from __future__ import annotations

import re
from typing import Any

import requests

from run_buddy.shared.types import LivePoint

GRAPHQL_URL = "https://livetrack.garmin.com/apollo/graphql"
SESSION_RE = re.compile(
    r"https?://livetrack\.garmin\.com/session/([^/]+)/token/([^/\s?]+)",
    re.IGNORECASE,
)

QUERY = """
query sessionAndPoints($sessionId:String!,$token:String!,$begin:String){
  session:sessionById(sessionId:$sessionId,token:$token){start end sessionId}
  points:trackPointsBySessionId(sessionId:$sessionId,token:$token,begin:$begin){
    trackPoints{
      fitnessPointData{
        totalDurationSecs speedMetersPerSec cadenceCyclesPerMin
        heartRateBeatsPerMin
      }
      dateTime
      speed
    }
  }
}
"""


def parse_share_url(url: str) -> tuple[str, str]:
    match = SESSION_RE.search(url.strip())
    if not match:
        raise ValueError("LiveTrack URL must look like https://livetrack.garmin.com/session/.../token/...")
    return match.group(1), match.group(2)


def fetch_session_and_points(
    session_id: str,
    token: str,
    begin: str | None = None,
) -> dict[str, Any]:
    response = requests.post(
        GRAPHQL_URL,
        json={
            "query": QUERY,
            "variables": {
                "sessionId": session_id,
                "token": token,
                "begin": begin,
            },
        },
        timeout=30,
    )
    response.raise_for_status()
    payload = response.json()
    if payload.get("errors"):
        raise RuntimeError(str(payload["errors"]))
    return payload.get("data") or {}


def latest_point(data: dict[str, Any]) -> LivePoint | None:
    points = ((data.get("points") or {}).get("trackPoints")) or []
    if not points:
        return None
    point = points[-1]
    fitness = point.get("fitnessPointData") or {}
    speed = fitness.get("speedMetersPerSec")
    if speed is None:
        speed = point.get("speed")
    speed_f = float(speed) if speed is not None else None
    pace = (26.8224 / speed_f) if speed_f and speed_f > 0 else None
    hr = fitness.get("heartRateBeatsPerMin")
    cadence = fitness.get("cadenceCyclesPerMin")
    # Business rule: LiveTrack cadenceCyclesPerMin is treated as steps/min for running when present.
    return LivePoint(
        datetime_iso=str(point.get("dateTime") or ""),
        heart_rate_bpm=float(hr) if hr is not None else None,
        cadence_spm=float(cadence) if cadence is not None else None,
        speed_m_s=speed_f,
        pace_min_per_mi=pace,
        total_duration_secs=(
            float(fitness["totalDurationSecs"])
            if fitness.get("totalDurationSecs") is not None
            else None
        ),
    )


def session_ended(data: dict[str, Any]) -> bool:
    session = data.get("session") or {}
    start = session.get("start")
    end = session.get("end")
    if not start or not end:
        return False
    try:
        from datetime import datetime

        start_dt = datetime.fromisoformat(str(start).replace("Z", "+00:00"))
        end_dt = datetime.fromisoformat(str(end).replace("Z", "+00:00"))
        return (end_dt - start_dt).total_seconds() < 86400 - 60
    except Exception:
        return False
