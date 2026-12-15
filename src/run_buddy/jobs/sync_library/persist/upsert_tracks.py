from __future__ import annotations

from run_buddy.shared.db import Database
from run_buddy.shared.types import SpotifyTrack


def upsert_track_bpm(
    db: Database,
    track: SpotifyTrack,
    bpm: float | None,
    source: str | None,
) -> None:
    half_time_ok = bool(bpm and bpm < 100)
    db.upsert_track(
        spotify_uri=track.uri,
        title=track.title,
        artist=track.artist,
        bpm=bpm,
        duration_ms=track.duration_ms or None,
        bpm_source=source,
        half_time_ok=half_time_ok,
        double_time_ok=False,
        verified=False,
    )
