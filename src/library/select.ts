import type { RankedTrack, TempoMatchMode, Track } from "./types.js";

export type SelectOptions = {
  targetBpm: number;
  toleranceBpm?: number;
  preferVerified?: boolean;
  excludeUris?: Iterable<string>;
  requireTags?: string[];
  allowHalfTime?: boolean;
  allowDoubleTime?: boolean;
};

function effectiveBpm(track: Track, mode: TempoMatchMode): number {
  if (mode === "half-time") return track.bpm * 2;
  if (mode === "double-time") return track.bpm / 2;
  return track.bpm;
}

function candidateModes(track: Track, options: SelectOptions): TempoMatchMode[] {
  const modes: TempoMatchMode[] = ["1:1"];
  if (options.allowHalfTime !== false && track.half_time_ok) modes.push("half-time");
  if (options.allowDoubleTime !== false && track.double_time_ok) modes.push("double-time");
  return modes;
}

export function rankTracksForTarget(
  tracks: Track[],
  options: SelectOptions,
): RankedTrack[] {
  const exclude = new Set(options.excludeUris ?? []);
  const tolerance = options.toleranceBpm ?? 4;
  const requireTags = options.requireTags ?? [];

  const ranked: RankedTrack[] = [];

  for (const track of tracks) {
    if (exclude.has(track.spotify_uri)) continue;
    if (requireTags.length > 0) {
      const tags = new Set(track.tags ?? []);
      if (!requireTags.every((tag) => tags.has(tag))) continue;
    }

    for (const mode of candidateModes(track, options)) {
      const bpm = effectiveBpm(track, mode);
      const delta = Math.abs(bpm - options.targetBpm);
      if (delta > tolerance) continue;
      let score = delta;
      if (options.preferVerified && track.verified) score -= 0.25;
      if (mode !== "1:1") score += 0.5;
      ranked.push({ track, effectiveBpm: bpm, mode, score });
    }
  }

  ranked.sort((a, b) => a.score - b.score || a.track.title.localeCompare(b.track.title));
  return ranked;
}

export function pickTrackForTarget(
  tracks: Track[],
  options: SelectOptions,
): RankedTrack | null {
  const ranked = rankTracksForTarget(tracks, options);
  return ranked[0] ?? null;
}
