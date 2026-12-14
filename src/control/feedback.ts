import { adjustCadenceForHeartRate, type HeartRateZone } from "./target.js";

export type ControlSample = {
  heartRate: number;
  actualCadence: number;
  targetCadence: number;
};

export type ControlDecision = {
  nextTargetCadence: number;
  songTargetBpm: number;
  reason: "hold" | "raise" | "lower";
};

export type ControllerConfig = {
  zone: HeartRateZone;
  stepSpm?: number;
  minCadence?: number;
  maxCadence?: number;
  deadbandSpm?: number;
};

export function stepController(
  sample: ControlSample,
  config: ControllerConfig,
): ControlDecision {
  const next = adjustCadenceForHeartRate(
    sample.targetCadence,
    sample.heartRate,
    config.zone,
    config.stepSpm ?? 2,
    config.minCadence ?? 150,
    config.maxCadence ?? 190,
  );

  const deadband = config.deadbandSpm ?? 1;
  let reason: ControlDecision["reason"] = "hold";
  if (next > sample.targetCadence + deadband) reason = "raise";
  else if (next < sample.targetCadence - deadband) reason = "lower";

  return {
    nextTargetCadence: reason === "hold" ? sample.targetCadence : next,
    songTargetBpm: reason === "hold" ? sample.targetCadence : next,
    reason,
  };
}
