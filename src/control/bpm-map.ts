import type { TempoMatchMode } from "../library/types.js";

export type MappedTempo = {
  songBpm: number;
  mode: TempoMatchMode;
  effectiveCadenceBpm: number;
};

export function mapSongBpmToCadence(
  songBpm: number,
  preferMode: TempoMatchMode = "1:1",
): MappedTempo {
  if (preferMode === "half-time") {
    return { songBpm, mode: "half-time", effectiveCadenceBpm: songBpm * 2 };
  }
  if (preferMode === "double-time") {
    return { songBpm, mode: "double-time", effectiveCadenceBpm: songBpm / 2 };
  }
  return { songBpm, mode: "1:1", effectiveCadenceBpm: songBpm };
}

export function chooseModeForCadence(
  songBpm: number,
  targetCadence: number,
  halfTimeOk: boolean,
  doubleTimeOk: boolean,
): MappedTempo {
  const candidates: MappedTempo[] = [
    mapSongBpmToCadence(songBpm, "1:1"),
  ];
  if (halfTimeOk) candidates.push(mapSongBpmToCadence(songBpm, "half-time"));
  if (doubleTimeOk) candidates.push(mapSongBpmToCadence(songBpm, "double-time"));

  candidates.sort(
    (a, b) =>
      Math.abs(a.effectiveCadenceBpm - targetCadence) -
      Math.abs(b.effectiveCadenceBpm - targetCadence),
  );
  return candidates[0]!;
}
