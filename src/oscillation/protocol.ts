export type OscillationConfig = {
  lowCadenceSpm: number;
  highCadenceSpm: number;
  intervalSeconds: number;
  cycles: number;
  warmUpSeconds: number;
  coolDownSeconds: number;
  sampleHz: number;
  startHigh?: boolean;
};

export type ProtocolPhase =
  | "warm_up"
  | "low"
  | "high"
  | "cool_down"
  | "done";

export type ProtocolStep = {
  tStart: number;
  tEnd: number;
  phase: ProtocolPhase;
  targetCadenceSpm: number | null;
  cycleIndex: number | null;
};

export const DEFAULT_OSCILLATION: OscillationConfig = {
  lowCadenceSpm: 156,
  highCadenceSpm: 176,
  intervalSeconds: 180,
  cycles: 4,
  warmUpSeconds: 300,
  coolDownSeconds: 180,
  sampleHz: 1,
  startHigh: false,
};

export function buildProtocol(config: OscillationConfig): ProtocolStep[] {
  const steps: ProtocolStep[] = [];
  let t = 0;

  const warmCadence = (config.lowCadenceSpm + config.highCadenceSpm) / 2;
  steps.push({
    tStart: t,
    tEnd: t + config.warmUpSeconds,
    phase: "warm_up",
    targetCadenceSpm: warmCadence,
    cycleIndex: null,
  });
  t += config.warmUpSeconds;

  for (let cycle = 0; cycle < config.cycles; cycle++) {
    const firstHigh = Boolean(config.startHigh);
    const first = firstHigh ? "high" : "low";
    const second = firstHigh ? "low" : "high";
    const firstCadence = first === "high" ? config.highCadenceSpm : config.lowCadenceSpm;
    const secondCadence = second === "high" ? config.highCadenceSpm : config.lowCadenceSpm;

    steps.push({
      tStart: t,
      tEnd: t + config.intervalSeconds,
      phase: first,
      targetCadenceSpm: firstCadence,
      cycleIndex: cycle,
    });
    t += config.intervalSeconds;

    steps.push({
      tStart: t,
      tEnd: t + config.intervalSeconds,
      phase: second,
      targetCadenceSpm: secondCadence,
      cycleIndex: cycle,
    });
    t += config.intervalSeconds;
  }

  steps.push({
    tStart: t,
    tEnd: t + config.coolDownSeconds,
    phase: "cool_down",
    targetCadenceSpm: warmCadence,
    cycleIndex: null,
  });

  return steps;
}

export function phaseAt(steps: ProtocolStep[], tSeconds: number): ProtocolStep | null {
  for (const step of steps) {
    if (tSeconds >= step.tStart && tSeconds < step.tEnd) return step;
  }
  return null;
}

export function totalDurationSeconds(steps: ProtocolStep[]): number {
  return steps.length === 0 ? 0 : steps[steps.length - 1]!.tEnd;
}
