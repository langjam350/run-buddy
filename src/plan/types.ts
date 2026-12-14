import type { TempoMatchMode } from "../library/types.js";

export type PlanMode = "steady" | "oscillation";

export type PlannedTrack = {
  spotify_uri: string;
  title: string;
  artist: string;
  bpm: number;
  effective_bpm: number;
  mode: TempoMatchMode;
  duration_ms: number;
};

export type PlanSegment = {
  phase: string;
  cycle_index: number | null;
  target_cadence_spm: number;
  t_start_seconds: number;
  t_end_seconds: number;
  intended_duration_ms: number;
  filled_duration_ms: number;
  timing_error_ms: number;
  tracks: PlannedTrack[];
};

export type RunPlan = {
  version: 1;
  mode: PlanMode;
  created_at: string;
  goal_label: string;
  total_duration_ms: number;
  segments: PlanSegment[];
  track_uris: string[];
};
