from __future__ import annotations

from run_buddy.jobs.plan_run.select_tracks.match_bpm import pick_match
from run_buddy.shared.types import LibraryTrack


def select_upcoming(
    tracks: list[LibraryTrack],
    target_cadence: float,
    *,
    count: int = 3,
    exclude: set[str] | None = None,
    tolerance: float = 4.0,
) -> list[str]:
    used = set(exclude or set())
    uris: list[str] = []
    for _ in range(count):
        match = pick_match(tracks, target_cadence, tolerance=tolerance, exclude=used)
        if match is None:
            match = pick_match(
                tracks, target_cadence, tolerance=tolerance + 8, exclude=used
            )
        if match is None:
            break
        uris.append(match.track.spotify_uri)
        used.add(match.track.spotify_uri)
    return uris
