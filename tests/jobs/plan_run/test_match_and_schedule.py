from __future__ import annotations

from run_buddy.jobs.plan_run.build_schedule.oscillation import build_oscillation_schedule
from run_buddy.jobs.plan_run.build_schedule.steady import build_steady_schedule
from run_buddy.jobs.plan_run.resolve_target.from_goal import resolve_target
from run_buddy.jobs.plan_run.select_tracks.match_bpm import pick_match
from run_buddy.shared.types import LibraryTrack


def test_resolve_zone2_and_pace() -> None:
    label, cadence = resolve_target(goal="zone2")
    assert "zone2" in label
    assert 165 <= cadence <= 175
    label, cadence = resolve_target(goal="pace", pace="9:09")
    assert cadence >= 150


def test_schedules() -> None:
    steady = build_steady_schedule(170, 600)
    assert steady[0].phase == "steady"
    osc = build_oscillation_schedule(cycles=2, interval_seconds=60, warmup_seconds=10, cooldown_seconds=10)
    assert any(s.phase == "low" for s in osc)
    assert any(s.phase == "high" for s in osc)


def test_half_time_match(library_tracks: list[LibraryTrack]) -> None:
    match = pick_match(library_tracks, 170, tolerance=2)
    assert match is not None
    assert match.effective_bpm == 170
