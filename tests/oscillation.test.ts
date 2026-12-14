import { describe, expect, it } from "vitest";
import {
  DEFAULT_OSCILLATION,
  buildProtocol,
  phaseAt,
  totalDurationSeconds,
} from "../src/oscillation/protocol.js";
import { simulateOscillationRun } from "../src/oscillation/simulate.js";
import { analyzeOscillationLog } from "../src/oscillation/analyze.js";
import { rowsToCsv, OSCILLATION_CSV_HEADER } from "../src/oscillation/log-format.js";

describe("oscillation protocol", () => {
  it("builds warm-up, square-wave cycles, and cool-down", () => {
    const steps = buildProtocol({
      ...DEFAULT_OSCILLATION,
      cycles: 2,
      intervalSeconds: 60,
      warmUpSeconds: 30,
      coolDownSeconds: 20,
    });
    expect(steps[0]?.phase).toBe("warm_up");
    expect(steps[steps.length - 1]?.phase).toBe("cool_down");
    expect(steps.filter((s) => s.phase === "low").length).toBe(2);
    expect(steps.filter((s) => s.phase === "high").length).toBe(2);
    expect(totalDurationSeconds(steps)).toBe(30 + 2 * 2 * 60 + 20);
  });

  it("returns the active phase at a timestamp", () => {
    const steps = buildProtocol({
      ...DEFAULT_OSCILLATION,
      warmUpSeconds: 10,
      intervalSeconds: 10,
      cycles: 1,
      coolDownSeconds: 5,
      startHigh: false,
    });
    expect(phaseAt(steps, 0)?.phase).toBe("warm_up");
    expect(phaseAt(steps, 10)?.phase).toBe("low");
    expect(phaseAt(steps, 20)?.phase).toBe("high");
  });

  it("simulates HR lag after cadence steps and analyzes settling", () => {
    const rows = simulateOscillationRun({
      config: {
        ...DEFAULT_OSCILLATION,
        warmUpSeconds: 30,
        coolDownSeconds: 20,
        intervalSeconds: 90,
        cycles: 2,
        lowCadenceSpm: 156,
        highCadenceSpm: 176,
        sampleHz: 1,
      },
      hrTimeConstantSeconds: 25,
      hrGainPerSpm: 0.5,
    });

    expect(rows.length).toBeGreaterThan(100);
    const csv = rowsToCsv(rows);
    expect(csv.startsWith(OSCILLATION_CSV_HEADER)).toBe(true);

    const analysis = analyzeOscillationLog(rows);
    expect(analysis.steadyStateByPhase.low?.meanHr).toBeLessThan(
      analysis.steadyStateByPhase.high?.meanHr ?? Infinity,
    );
    const lowHigh = analysis.steps.filter(
      (s) =>
        (s.fromPhase === "low" && s.toPhase === "high") ||
        (s.fromPhase === "high" && s.toPhase === "low"),
    );
    expect(lowHigh.length).toBeGreaterThan(0);
    expect(lowHigh[0]?.hrLagSeconds).not.toBeNull();
    expect(lowHigh[0]?.hrLagSeconds!).toBeGreaterThan(5);
    expect(lowHigh[0]?.settlingTimeSeconds).not.toBeNull();
  });
});

