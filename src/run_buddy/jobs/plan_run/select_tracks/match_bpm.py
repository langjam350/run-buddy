from __future__ import annotations

from run_buddy.shared.types import LibraryTrack, TempoMatch


def effective_bpm(track: LibraryTrack, mode: str) -> float:
    if mode == "half-time":
        return track.bpm * 2
    if mode == "double-time":
        return track.bpm / 2
    return track.bpm


def candidate_modes(track: LibraryTrack) -> list[str]:
    modes = ["1:1"]
    if track.half_time_ok:
        modes.append("half-time")
    if track.double_time_ok:
        modes.append("double-time")
    return modes


def rank_matches(
    tracks: list[LibraryTrack],
    target_bpm: float,
    *,
    tolerance: float = 4.0,
    exclude: set[str] | None = None,
) -> list[TempoMatch]:
    exclude = exclude or set()
    ranked: list[TempoMatch] = []
    for track in tracks:
        if track.spotify_uri in exclude:
            continue
        for mode in candidate_modes(track):
            bpm = effective_bpm(track, mode)
            delta = abs(bpm - target_bpm)
            if delta > tolerance:
                continue
            score = delta
            if track.verified:
                score -= 0.25
            if mode != "1:1":
                score += 0.5
            ranked.append(TempoMatch(track, mode, bpm, score))
    ranked.sort(key=lambda m: (m.score, m.track.title))
    return ranked


def pick_match(
    tracks: list[LibraryTrack],
    target_bpm: float,
    *,
    tolerance: float = 4.0,
    exclude: set[str] | None = None,
) -> TempoMatch | None:
    ranked = rank_matches(tracks, target_bpm, tolerance=tolerance, exclude=exclude)
    return ranked[0] if ranked else None
