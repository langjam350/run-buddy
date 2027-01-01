from __future__ import annotations

from run_buddy.jobs.sync_library.fetch_playlist.get_tracks import get_tracks
from run_buddy.jobs.sync_library.lookup_tempo.fetch_bpm import fetch_bpm
from run_buddy.jobs.sync_library.persist.upsert_tracks import upsert_track_bpm
from run_buddy.shared.config import Settings
from run_buddy.shared.db import Database
from run_buddy.shared.spotify import SpotifyClient
from run_buddy.shared.tempo import ClaudeBpmEstimator, GetSongBpmClient


def run_sync_library(settings: Settings, playlist: str) -> dict:
    if not playlist:
        raise SystemExit("Pass --playlist or set RUN_BUDDY_DEFAULT_PLAYLIST")
    db = Database(settings.db_path)
    spotify = SpotifyClient(settings)
    providers = []
    if settings.getsongbpm_api_key and not settings.getsongbpm_api_key.startswith("your_"):
        providers.append(("getsongbpm", GetSongBpmClient(settings.getsongbpm_api_key)))
    if settings.anthropic_api_key:
        providers.append(("ai_estimate", ClaudeBpmEstimator(settings.anthropic_api_key)))
    tracks = get_tracks(spotify, playlist)
    found = 0
    missing = 0
    for track in tracks:
        existing = db.effective_bpm(track.uri)
        if existing is not None:
            upsert_track_bpm(db, track, existing, "cache")
            found += 1
            continue
        bpm, source = fetch_bpm(providers, track.title, track.artist)
        if bpm is None:
            missing += 1
            upsert_track_bpm(db, track, None, None)
        else:
            found += 1
            upsert_track_bpm(db, track, bpm, source)
    counts = db.track_counts()
    return {
        "playlist": playlist,
        "fetched": len(tracks),
        "with_bpm": found,
        "missing_bpm": missing,
        "library_total": counts["total"],
        "library_with_bpm": counts["with_bpm"],
    }
