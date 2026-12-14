import {
  buildProtocol,
  phaseAt,
  totalDurationSeconds,
  type OscillationConfig,
} from "./protocol.js";
import type { OscillationLogRow } from "./log-format.js";

export type SimulateOptions = {
  config: OscillationConfig;
  steadyPaceMinPerMi?: number;
  hrBaseline?: number;
  hrGainPerSpm?: number;
  hrTimeConstantSeconds?: number;
  cadenceTrackingLagSeconds?: number;
  startedAt?: Date;
};

export function simulateOscillationRun(options: SimulateOptions): OscillationLogRow[] {
  const {
    config,
    steadyPaceMinPerMi = 9.15,
    hrBaseline = 128,
    hrGainPerSpm = 0.35,
    hrTimeConstantSeconds = 45,
    cadenceTrackingLagSeconds = 2,
    startedAt = new Date("2026-01-01T12:00:00.000Z"),
  } = options;

  const steps = buildProtocol(config);
  const duration = totalDurationSeconds(steps);
  const dt = 1 / config.sampleHz;
  const midCadence = (config.lowCadenceSpm + config.highCadenceSpm) / 2;

  let hr = hrBaseline;
  let actualCadence = midCadence;
  const rows: OscillationLogRow[] = [];

  for (let t = 0; t < duration; t += dt) {
    const step = phaseAt(steps, t);
    if (!step) break;

    const target = step.targetCadenceSpm ?? midCadence;
    const alphaCadence = 1 - Math.exp(-dt / Math.max(cadenceTrackingLagSeconds, 0.1));
    actualCadence += (target - actualCadence) * alphaCadence;

    const hrTarget = hrBaseline + (target - midCadence) * hrGainPerSpm;
    const alphaHr = 1 - Math.exp(-dt / Math.max(hrTimeConstantSeconds, 0.1));
    hr += (hrTarget - hr) * alphaHr;

    const ts = new Date(startedAt.getTime() + t * 1000);
    rows.push({
      ts_iso: ts.toISOString(),
      t_seconds: Number(t.toFixed(3)),
      phase: step.phase,
      cycle_index: step.cycleIndex,
      target_cadence_spm: step.targetCadenceSpm,
      actual_cadence_spm: Number(actualCadence.toFixed(2)),
      heart_rate_bpm: Number(hr.toFixed(2)),
      pace_min_per_mi: steadyPaceMinPerMi,
      song_uri: null,
      song_bpm: step.targetCadenceSpm,
      song_mode: "1:1",
    });
  }

  return rows;
}
