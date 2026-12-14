import { pickTrackForTarget } from "../library/select.js";
import type { Track } from "../library/types.js";
import {
  DEFAULT_OSCILLATION,
  buildProtocol,
  type OscillationConfig,
} from "../oscillation/protocol.js";
import type { PlanSegment, PlannedTrack, RunPlan } from "./types.js";

export type SteadyPlanOptions = {
  targetCadenceSpm: number;
  totalDurationMs: number;
  toleranceBpm?: number;
  goalLabel?: string;
};

export type OscillationPlanOptions = {
  config?: Partial<OscillationConfig>;
  toleranceBpm?: number;
  goalLabel?: string;
};

const DEFAULT_TRACK_MS = 210_000;

function toPlanned(track: Track, effectiveBpm: number, mode: PlannedTrack["mode"]): PlannedTrack {
  return {
    spotify_uri: track.spotify_uri,
    title: track.title,
    artist: track.artist,
    bpm: track.bpm,
    effective_bpm: effectiveBpm,
    mode,
    duration_ms: track.duration_ms ?? DEFAULT_TRACK_MS,
  };
}

function fillSegment(
  tracks: Track[],
  targetCadence: number,
  intendedDurationMs: number,
  used: Set<string>,
  toleranceBpm: number,
  preferTags?: string[],
): { planned: PlannedTrack[]; filledMs: number } {
  const planned: PlannedTrack[] = [];
  let filledMs = 0;

  while (filledMs < intendedDurationMs) {
    const remaining = intendedDurationMs - filledMs;
    let pick = pickTrackForTarget(tracks, {
      targetBpm: targetCadence,
      toleranceBpm,
      excludeUris: used,
      preferVerified: true,
      requireTags: preferTags,
    });

    if (!pick && preferTags?.length) {
      pick = pickTrackForTarget(tracks, {
        targetBpm: targetCadence,
        toleranceBpm,
        excludeUris: used,
        preferVerified: true,
      });
    }

    if (!pick) {
      pick = pickTrackForTarget(tracks, {
        targetBpm: targetCadence,
        toleranceBpm: toleranceBpm + 8,
        preferVerified: true,
      });
    }

    if (!pick) break;

    const plannedTrack = toPlanned(pick.track, pick.effectiveBpm, pick.mode);
    if (planned.length > 0 && plannedTrack.duration_ms > remaining * 1.5) {
      break;
    }

    planned.push(plannedTrack);
    used.add(plannedTrack.spotify_uri);
    filledMs += plannedTrack.duration_ms;

    if (plannedTrack.duration_ms >= remaining) break;
  }

  return { planned, filledMs };
}

function segmentFromFill(
  phase: string,
  cycleIndex: number | null,
  targetCadence: number,
  tStart: number,
  tEnd: number,
  fill: { planned: PlannedTrack[]; filledMs: number },
): PlanSegment {
  const intended = Math.round((tEnd - tStart) * 1000);
  return {
    phase,
    cycle_index: cycleIndex,
    target_cadence_spm: targetCadence,
    t_start_seconds: tStart,
    t_end_seconds: tEnd,
    intended_duration_ms: intended,
    filled_duration_ms: fill.filledMs,
    timing_error_ms: fill.filledMs - intended,
    tracks: fill.planned,
  };
}

export function buildSteadyPlan(tracks: Track[], options: SteadyPlanOptions): RunPlan {
  const used = new Set<string>();
  const fill = fillSegment(
    tracks,
    options.targetCadenceSpm,
    options.totalDurationMs,
    used,
    options.toleranceBpm ?? 4,
    ["zone2"],
  );

  const durationSec = options.totalDurationMs / 1000;
  const segment = segmentFromFill(
    "steady",
    null,
    options.targetCadenceSpm,
    0,
    durationSec,
    fill,
  );

  return finalizePlan("steady", options.goalLabel ?? `steady-${options.targetCadenceSpm}`, [
    segment,
  ]);
}

export function buildOscillationPlan(
  tracks: Track[],
  options: OscillationPlanOptions = {},
): RunPlan {
  const config: OscillationConfig = { ...DEFAULT_OSCILLATION, ...options.config };
  const steps = buildProtocol(config);
  const used = new Set<string>();
  const segments: PlanSegment[] = [];
  const tolerance = options.toleranceBpm ?? 4;

  for (const step of steps) {
    if (step.phase === "done" || step.targetCadenceSpm === null) continue;
    const intendedMs = Math.round((step.tEnd - step.tStart) * 1000);
    const tags =
      step.phase === "low"
        ? ["low"]
        : step.phase === "high"
          ? ["high"]
          : step.phase === "warm_up" || step.phase === "cool_down"
            ? ["warmup"]
            : undefined;
    const fill = fillSegment(
      tracks,
      step.targetCadenceSpm,
      intendedMs,
      used,
      tolerance,
      tags,
    );
    segments.push(
      segmentFromFill(
        step.phase,
        step.cycleIndex,
        step.targetCadenceSpm,
        step.tStart,
        step.tEnd,
        fill,
      ),
    );
  }

  return finalizePlan(
    "oscillation",
    options.goalLabel ??
      `osc-${config.lowCadenceSpm}-${config.highCadenceSpm}-${config.intervalSeconds}s`,
    segments,
  );
}

function finalizePlan(
  mode: RunPlan["mode"],
  goalLabel: string,
  segments: PlanSegment[],
): RunPlan {
  const track_uris = segments.flatMap((s) => s.tracks.map((t) => t.spotify_uri));
  const total_duration_ms = segments.reduce((sum, s) => sum + s.filled_duration_ms, 0);
  return {
    version: 1,
    mode,
    created_at: new Date().toISOString(),
    goal_label: goalLabel,
    total_duration_ms,
    segments,
    track_uris,
  };
}
