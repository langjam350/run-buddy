from __future__ import annotations

from run_buddy.jobs.plan_run.build_schedule.oscillation import build_oscillation_schedule
from run_buddy.jobs.plan_run.build_schedule.steady import build_steady_schedule
from run_buddy.jobs.plan_run.create_playlist.push_spotify import push_spotify_playlist
from run_buddy.jobs.plan_run.persist_plan.save import save_plan
from run_buddy.jobs.plan_run.resolve_target.from_goal import resolve_target
from run_buddy.jobs.plan_run.select_tracks.fill_segment import fill_segment
from run_buddy.shared.config import DEFAULT_TOLERANCE_BPM, Settings
from run_buddy.shared.db import Database, TrackRow
from run_buddy.shared.spotify import SpotifyClient
from run_buddy.shared.types import LibraryTrack, PlanSegment, RunPlan


def _to_library(rows: list[TrackRow]) -> list[LibraryTrack]:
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


def run_plan(
    settings: Settings,
    *,
    goal: str = "zone2",
    cadence: int | None = None,
    pace: str | None = None,
    mode: str = "steady",
    minutes: float = 45.0,
    low: float | None = None,
    high: float | None = None,
    interval_seconds: int | None = None,
    cycles: int | None = None,
    push_playlist: bool = True,
) -> dict:
    db = Database(settings.db_path)
    tracks = _to_library(db.list_tracks_with_bpm())
    if not tracks:
        raise SystemExit("Library empty. Run: run-buddy sync-library --playlist <id>")

    label, target = resolve_target(goal=goal, cadence=cadence, pace=pace)
    if mode == "oscillation":
        steps = build_oscillation_schedule(
            low=low or 156,
            high=high or 176,
            interval_seconds=interval_seconds or 180,
            cycles=cycles or 3,
        )
        plan_mode = "oscillation"
    else:
        steps = build_steady_schedule(target, minutes * 60)
        plan_mode = "steady"

    used: set[str] = set()
    segments: list[PlanSegment] = []
    for step in steps:
        intended = int((step.t_end_seconds - step.t_start_seconds) * 1000)
        planned, filled = fill_segment(
            tracks,
            step.target_cadence_spm,
            intended,
            used,
            tolerance=DEFAULT_TOLERANCE_BPM,
        )
        segments.append(
            PlanSegment(
                phase=step.phase,
                cycle_index=step.cycle_index,
                target_cadence_spm=step.target_cadence_spm,
                t_start_seconds=step.t_start_seconds,
                t_end_seconds=step.t_end_seconds,
                intended_duration_ms=intended,
                filled_duration_ms=filled,
                timing_error_ms=filled - intended,
                tracks=planned,
            )
        )

    uris = [t.spotify_uri for s in segments for t in s.tracks]
    plan = RunPlan(
        mode=plan_mode,
        goal_label=label,
        segments=segments,
        track_uris=uris,
        total_duration_ms=sum(s.filled_duration_ms for s in segments),
        target_cadence_spm=target,
    )

    playlist_id = None
    playlist_uri = None
    if push_playlist:
        spotify = SpotifyClient(settings)
        pushed = push_spotify_playlist(spotify, plan)
        playlist_id = pushed["id"]
        playlist_uri = pushed["uri"]
        try:
            spotify.start_playlist(playlist_uri)
        except Exception:
            pass

    plan_id = save_plan(
        db, plan, playlist_id=playlist_id, playlist_uri=playlist_uri
    )
    return {
        "plan_id": plan_id,
        "mode": plan.mode,
        "goal_label": plan.goal_label,
        "target_cadence_spm": plan.target_cadence_spm,
        "tracks": len(plan.track_uris),
        "playlist_id": playlist_id,
        "playlist_uri": playlist_uri,
        "total_duration_min": round(plan.total_duration_ms / 60000, 1),
    }
