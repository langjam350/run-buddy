from __future__ import annotations

from run_buddy.shared.types import ActivitySample, AlignedRow, RunPlan


def sample_at(samples: list[ActivitySample], t_seconds: float) -> ActivitySample | None:
    if not samples:
        return None
    best = samples[0]
    best_delta = abs(best.t_seconds - t_seconds)
    for sample in samples:
        delta = abs(sample.t_seconds - t_seconds)
        if delta < best_delta:
            best = sample
            best_delta = delta
    return best


def align_plan_to_activity(plan: RunPlan, samples: list[ActivitySample]) -> list[AlignedRow]:
    rows: list[AlignedRow] = []
    for segment in plan.segments:
        t = segment.t_start_seconds
        while t < segment.t_end_seconds:
            sample = sample_at(samples, t)
            elapsed_ms = 0
            song_uri = song_bpm = song_mode = None
            for track in segment.tracks:
                start = segment.t_start_seconds + elapsed_ms / 1000.0
                end = start + track.duration_ms / 1000.0
                if start <= t < end:
                    song_uri = track.spotify_uri
                    song_bpm = track.effective_bpm
                    song_mode = track.mode
                    break
                elapsed_ms += track.duration_ms
            rows.append(
                AlignedRow(
                    t_seconds=round(t, 3),
                    phase=segment.phase,
                    cycle_index=segment.cycle_index,
                    target_cadence_spm=segment.target_cadence_spm,
                    actual_cadence_spm=sample.cadence_spm if sample else None,
                    heart_rate_bpm=sample.heart_rate_bpm if sample else None,
                    pace_min_per_mi=sample.pace_min_per_mi if sample else None,
                    song_uri=song_uri,
                    song_bpm=song_bpm,
                    song_mode=song_mode,
                )
            )
            t += 1.0
    return rows
