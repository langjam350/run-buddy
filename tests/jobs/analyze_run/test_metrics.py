from __future__ import annotations

from run_buddy.jobs.analyze_run.align.join_plan import align_plan_to_activity
from run_buddy.jobs.analyze_run.estimate_response.metrics import estimate_response
from run_buddy.jobs.analyze_run.suggest_next.cadence import suggest_next_cadence
from run_buddy.shared.types import ActivitySample, RunPlan


def _synthetic_samples(plan: RunPlan) -> list[ActivitySample]:
    samples: list[ActivitySample] = []
    mid = 166.0
    hr = 128.0
    cadence = mid
    end = plan.segments[-1].t_end_seconds
    t = 0.0
    while t < end:
        segment = next(
            (s for s in plan.segments if s.t_start_seconds <= t < s.t_end_seconds),
            plan.segments[-1],
        )
        target = segment.target_cadence_spm
        cadence += (target - cadence) * 0.4
        hr_target = 128.0 + (target - mid) * 0.45
        hr += (hr_target - hr) * 0.08
        speed = 26.8224 / 9.15
        samples.append(
            ActivitySample(t, hr, cadence, 9.15, speed)
        )
        t += 1.0
    return samples


def test_align_and_estimate(sample_plan: RunPlan) -> None:
    samples = _synthetic_samples(sample_plan)
    rows = align_plan_to_activity(sample_plan, samples)
    assert len(rows) > 50
    metrics = estimate_response(rows)
    steady = metrics["steady_state_by_phase"]
    assert steady["low"]["mean_hr"] < steady["high"]["mean_hr"]
    steps = [
        s
        for s in metrics["steps"]
        if s["from_phase"] in {"low", "high"} and s["to_phase"] in {"low", "high"}
    ]
    assert steps
    assert steps[0]["hr_lag_seconds"] is not None


def test_suggest_next_cadence() -> None:
    assert suggest_next_cadence(170, 150) == 168
    assert suggest_next_cadence(170, 120) == 172
    assert suggest_next_cadence(170, 132) == 170
