import type { RunPlan } from "../plan/types.js";
import type { ActivitySeries } from "./types.js";

export type SyntheticActivityOptions = {
  plan: RunPlan;
  hrBaseline?: number;
  hrGainPerSpm?: number;
  hrTimeConstantSeconds?: number;
  cadenceTrackingLagSeconds?: number;
  steadyPaceMinPerMi?: number;
  sampleHz?: number;
  startedAt?: string;
};

export function synthesizeActivityFromPlan(
  options: SyntheticActivityOptions,
): ActivitySeries {
  const {
    plan,
    hrBaseline = 128,
    hrGainPerSpm = 0.4,
    hrTimeConstantSeconds = 40,
    cadenceTrackingLagSeconds = 2,
    steadyPaceMinPerMi = 9.15,
    sampleHz = 1,
    startedAt = "2026-01-01T12:00:00.000Z",
  } = options;

  const mid =
    plan.segments.reduce((s, seg) => s + seg.target_cadence_spm, 0) /
    Math.max(plan.segments.length, 1);
  const end = plan.segments[plan.segments.length - 1]?.t_end_seconds ?? 0;
  const speed = 26.8224 / steadyPaceMinPerMi;

  let hr = hrBaseline;
  let cadence = mid;
  const samples = [];

  for (let t = 0; t < end; t += 1 / sampleHz) {
    const segment =
      plan.segments.find((s) => t >= s.t_start_seconds && t < s.t_end_seconds) ??
      plan.segments[plan.segments.length - 1];
    const target = segment?.target_cadence_spm ?? mid;
    const dt = 1 / sampleHz;
    const aCad = 1 - Math.exp(-dt / Math.max(cadenceTrackingLagSeconds, 0.1));
    cadence += (target - cadence) * aCad;
    const hrTarget = hrBaseline + (target - mid) * hrGainPerSpm;
    const aHr = 1 - Math.exp(-dt / Math.max(hrTimeConstantSeconds, 0.1));
    hr += (hrTarget - hr) * aHr;
    samples.push({
      t_seconds: Number(t.toFixed(3)),
      heart_rate_bpm: Number(hr.toFixed(2)),
      cadence_spm: Number(cadence.toFixed(2)),
      pace_min_per_mi: steadyPaceMinPerMi,
      speed_m_s: speed,
    });
  }

  return {
    source: "synthetic",
    started_at: startedAt,
    samples,
  };
}
