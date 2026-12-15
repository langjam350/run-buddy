from __future__ import annotations

from run_buddy.jobs.plan_run.select_tracks.match_bpm import pick_match
from run_buddy.shared.types import LibraryTrack, PlannedTrack


DEFAULT_TRACK_MS = 210_000


def fill_segment(
    tracks: list[LibraryTrack],
    target_cadence: float,
    intended_duration_ms: int,
    used: set[str],
    *,
    tolerance: float = 4.0,
) -> tuple[list[PlannedTrack], int]:
    planned: list[PlannedTrack] = []
    filled = 0
    while filled < intended_duration_ms:
        remaining = intended_duration_ms - filled
        match = pick_match(tracks, target_cadence, tolerance=tolerance, exclude=used)
        if match is None:
            match = pick_match(
                tracks, target_cadence, tolerance=tolerance + 8, exclude=used
            )
        if match is None:
            match = pick_match(tracks, target_cadence, tolerance=tolerance + 8)
        if match is None:
            break
        duration = match.track.duration_ms or DEFAULT_TRACK_MS
        if planned and duration > remaining * 1.5:
            break
        planned.append(
            PlannedTrack(
                spotify_uri=match.track.spotify_uri,
                title=match.track.title,
                artist=match.track.artist,
                bpm=match.track.bpm,
                effective_bpm=match.effective_bpm,
                mode=match.mode,
                duration_ms=duration,
            )
        )
        used.add(match.track.spotify_uri)
        filled += duration
        if duration >= remaining:
            break
    return planned, filled
