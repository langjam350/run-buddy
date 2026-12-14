import type { OscillationLogRow } from "./log-format.js";

export type StepResponseMetrics = {
  cycleIndex: number;
  fromPhase: string;
  toPhase: string;
  stepAtSeconds: number;
  targetDeltaSpm: number;
  hrLagSeconds: number | null;
  settlingTimeSeconds: number | null;
  steadyStateHr: number | null;
  steadyStateCadence: number | null;
};

export type OscillationAnalysis = {
  steps: StepResponseMetrics[];
  steadyStateByPhase: Record<string, { meanHr: number; meanCadence: number; n: number }>;
};

function mean(values: number[]): number {
  if (values.length === 0) return NaN;
  return values.reduce((a, b) => a + b, 0) / values.length;
}

export function analyzeOscillationLog(rows: OscillationLogRow[]): OscillationAnalysis {
  const steadyStateByPhase: OscillationAnalysis["steadyStateByPhase"] = {};

  for (const phase of ["low", "high", "warm_up", "cool_down"]) {
    const phaseRows = rows.filter((r) => r.phase === phase);
    if (phaseRows.length === 0) continue;
    const tail = phaseRows.slice(Math.floor(phaseRows.length * 0.7));
    steadyStateByPhase[phase] = {
      meanHr: mean(tail.map((r) => r.heart_rate_bpm ?? NaN).filter(Number.isFinite)),
      meanCadence: mean(
        tail.map((r) => r.actual_cadence_spm ?? NaN).filter(Number.isFinite),
      ),
      n: tail.length,
    };
  }

  const steps: StepResponseMetrics[] = [];
  for (let i = 1; i < rows.length; i++) {
    const prev = rows[i - 1]!;
    const curr = rows[i]!;
    if (prev.phase === curr.phase) continue;
    if (curr.phase !== "low" && curr.phase !== "high") continue;
    if (curr.cycle_index === null) continue;

    let phaseEnd = rows.length;
    for (let k = i + 1; k < rows.length; k++) {
      if (rows[k]!.phase !== curr.phase || rows[k]!.cycle_index !== curr.cycle_index) {
        phaseEnd = k;
        break;
      }
    }
    const window = rows.slice(i, phaseEnd);
    const target = curr.target_cadence_spm;
    const prevTarget = prev.target_cadence_spm;
    if (target === null || prevTarget === null) continue;
    if (window.length < 5) continue;

    const hrBefore = prev.heart_rate_bpm;
    const hrSeries = window
      .map((r) => ({ t: r.t_seconds - curr.t_seconds, hr: r.heart_rate_bpm }))
      .filter((p) => p.hr !== null) as { t: number; hr: number }[];

    const steady = hrSeries.slice(Math.floor(hrSeries.length * 0.7));
    const steadyStateHr = mean(steady.map((p) => p.hr));
    if (!Number.isFinite(steadyStateHr) || hrBefore === null) continue;

    const deltaHr = steadyStateHr - hrBefore;
    const threshold = hrBefore + 0.63 * deltaHr;

    let hrLagSeconds: number | null = null;
    if (Math.abs(deltaHr) > 0.5) {
      const hit = hrSeries.find((p) =>
        deltaHr > 0 ? p.hr >= threshold : p.hr <= threshold,
      );
      hrLagSeconds = hit ? hit.t : null;
    }

    const band = Math.max(0.25, 0.1 * Math.abs(deltaHr));
    let settlingTimeSeconds: number | null = null;
    for (let j = 0; j < hrSeries.length; j++) {
      const rest = hrSeries.slice(j);
      if (rest.every((p) => Math.abs(p.hr - steadyStateHr) <= band)) {
        settlingTimeSeconds = rest[0]?.t ?? null;
        break;
      }
    }

    steps.push({
      cycleIndex: curr.cycle_index,
      fromPhase: prev.phase,
      toPhase: curr.phase,
      stepAtSeconds: curr.t_seconds,
      targetDeltaSpm: target - prevTarget,
      hrLagSeconds,
      settlingTimeSeconds,
      steadyStateHr,
      steadyStateCadence: mean(
        window
          .slice(Math.floor(window.length * 0.7))
          .map((r) => r.actual_cadence_spm ?? NaN)
          .filter(Number.isFinite),
      ),
    });
  }

  return { steps, steadyStateByPhase };
}
