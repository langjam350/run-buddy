import type { RunPlan } from "../plan/types.js";
import type { OscillationLogRow } from "../oscillation/log-format.js";
import type { ActivitySample, ActivitySeries } from "./types.js";

function sampleAt(samples: ActivitySample[], tSeconds: number): ActivitySample | null {
  if (samples.length === 0) return null;
  let best = samples[0]!;
  let bestDelta = Math.abs(best.t_seconds - tSeconds);
  for (const sample of samples) {
    const delta = Math.abs(sample.t_seconds - tSeconds);
    if (delta < bestDelta) {
      best = sample;
      bestDelta = delta;
    }
  }
  return best;
}

export function alignPlanToActivity(
  plan: RunPlan,
  activity: ActivitySeries,
  sampleHz = 1,
): OscillationLogRow[] {
  const rows: OscillationLogRow[] = [];
  const startedAt = activity.started_at
    ? new Date(activity.started_at)
    : new Date("2026-01-01T12:00:00.000Z");

  for (const segment of plan.segments) {
    for (let t = segment.t_start_seconds; t < segment.t_end_seconds; t += 1 / sampleHz) {
      const sample = sampleAt(activity.samples, t);
      let elapsed = 0;
      let songUri: string | null = null;
      let songBpm: number | null = null;
      let songMode: string | null = null;
      for (const track of segment.tracks) {
        const start = segment.t_start_seconds + elapsed / 1000;
        const end = start + track.duration_ms / 1000;
        if (t >= start && t < end) {
          songUri = track.spotify_uri;
          songBpm = track.effective_bpm;
          songMode = track.mode;
          break;
        }
        elapsed += track.duration_ms;
      }

      const ts = new Date(startedAt.getTime() + t * 1000);
      rows.push({
        ts_iso: ts.toISOString(),
        t_seconds: Number(t.toFixed(3)),
        phase: segment.phase,
        cycle_index: segment.cycle_index,
        target_cadence_spm: segment.target_cadence_spm,
        actual_cadence_spm: sample?.cadence_spm ?? null,
        heart_rate_bpm: sample?.heart_rate_bpm ?? null,
        pace_min_per_mi: sample?.pace_min_per_mi ?? null,
        song_uri: songUri,
        song_bpm: songBpm,
        song_mode: songMode,
      });
    }
  }

  return rows;
}
