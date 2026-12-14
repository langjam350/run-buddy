export type HeartRateZone = {
  name: string;
  minBpm: number;
  maxBpm: number;
};

export const JAMES_ZONE_2: HeartRateZone = {
  name: "zone2",
  minBpm: 124,
  maxBpm: 143,
};

export const HALF_MARATHON_PACE_MIN_PER_MI = 9 + 9 / 60;

export type CadenceGoal =
  | { kind: "zone"; zone: HeartRateZone; baseCadenceSpm: number }
  | { kind: "pace"; targetPaceMinPerMi: number; baseCadenceSpm: number }
  | { kind: "fixed"; cadenceSpm: number };

export function cadenceFromGoal(goal: CadenceGoal): number {
  if (goal.kind === "fixed") return goal.cadenceSpm;
  return goal.baseCadenceSpm;
}

export function adjustCadenceForHeartRate(
  currentCadence: number,
  heartRate: number,
  zone: HeartRateZone,
  stepSpm = 2,
  minCadence = 150,
  maxCadence = 190,
): number {
  // Business rule: nudge cadence down when HR is above the zone ceiling, up when below the floor.
  let next = currentCadence;
  if (heartRate > zone.maxBpm) next -= stepSpm;
  else if (heartRate < zone.minBpm) next += stepSpm;
  return clamp(next, minCadence, maxCadence);
}

export function paceToSuggestedCadence(
  paceMinPerMi: number,
  referencePace = HALF_MARATHON_PACE_MIN_PER_MI,
  referenceCadence = 170,
): number {
  const ratio = referencePace / paceMinPerMi;
  return clamp(Math.round(referenceCadence * Math.sqrt(ratio)), 150, 190);
}

function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value));
}
