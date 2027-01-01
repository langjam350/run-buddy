from __future__ import annotations

from pathlib import Path

import pytest

from run_buddy.shared.config import Settings
from run_buddy.shared.db import Database
from run_buddy.shared.types import LibraryTrack, RunPlan


@pytest.fixture
def tmp_settings(tmp_path: Path) -> Settings:
    data_dir = tmp_path / ".run-buddy"
    data_dir.mkdir()
    return Settings(
        spotify_client_id="test-id",
        spotify_client_secret="test-secret",
        spotify_redirect_uri="http://127.0.0.1:8787/callback",
        spotify_scopes="playlist-modify-private",
        garmin_personal_api_key="garmin-key",
        getsongbpm_api_key="bpm-key",
        anthropic_api_key="anthropic-key",
        default_playlist="spotify:playlist:test",
        default_goal="zone2",
        default_cadence=170,
        poll_seconds=60,
        adjust_seconds=600,
        db_path=data_dir / "test.sqlite3",
        token_path=data_dir / "spotify-tokens.json",
        data_dir=data_dir,
        pid_path=data_dir / "session.pid",
    )


@pytest.fixture
def db(tmp_settings: Settings) -> Database:
    return Database(tmp_settings.db_path)


@pytest.fixture
def library_tracks() -> list[LibraryTrack]:
    return [
        LibraryTrack("spotify:track:a", "A", "Artist", 168, 180000),
        LibraryTrack("spotify:track:b", "B", "Artist", 156, 180000, half_time_ok=False),
        LibraryTrack("spotify:track:c", "C", "Artist", 176, 180000),
        LibraryTrack("spotify:track:d", "D", "Artist", 85, 210000, half_time_ok=True),
        LibraryTrack("spotify:track:e", "E", "Artist", 170, 240000),
        LibraryTrack("spotify:track:f", "F", "Artist", 164, 200000),
    ]


@pytest.fixture
def seed_db(db: Database, library_tracks: list[LibraryTrack]) -> Database:
    for track in library_tracks:
        db.upsert_track(
            spotify_uri=track.spotify_uri,
            title=track.title,
            artist=track.artist,
            bpm=track.bpm,
            duration_ms=track.duration_ms,
            bpm_source="manual",
            half_time_ok=track.half_time_ok,
            double_time_ok=track.double_time_ok,
            verified=True,
        )
    return db


@pytest.fixture
def sample_plan(library_tracks: list[LibraryTrack]) -> RunPlan:
    from run_buddy.jobs.plan_run.build_schedule.oscillation import build_oscillation_schedule
    from run_buddy.jobs.plan_run.select_tracks.fill_segment import fill_segment
    from run_buddy.shared.types import PlanSegment

    steps = build_oscillation_schedule(
        low=156,
        high=176,
        interval_seconds=60,
        cycles=1,
        warmup_seconds=30,
        cooldown_seconds=20,
    )
    used: set[str] = set()
    segments = []
    for step in steps:
        intended = int((step.t_end_seconds - step.t_start_seconds) * 1000)
        planned, filled = fill_segment(
            library_tracks, step.target_cadence_spm, intended, used, tolerance=8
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
    return RunPlan(
        mode="oscillation",
        goal_label="test-osc",
        segments=segments,
        track_uris=uris,
        total_duration_ms=sum(s.filled_duration_ms for s in segments),
        target_cadence_spm=166,
    )
