import { describe, expect, it } from "vitest";
import { loadLibrary } from "../src/library/load.js";
import { buildOscillationPlan, buildSteadyPlan } from "../src/plan/build.js";

describe("playlist planner", () => {
  const library = loadLibrary("data/tracks.example.json");

  it("builds a steady plan with tracks near the target cadence", () => {
    const plan = buildSteadyPlan(library.tracks, {
      targetCadenceSpm: 168,
      totalDurationMs: 20 * 60 * 1000,
    });
    expect(plan.mode).toBe("steady");
    expect(plan.track_uris.length).toBeGreaterThan(0);
    expect(plan.segments[0]?.tracks.every((t) => Math.abs(t.effective_bpm - 168) <= 12)).toBe(
      true,
    );
  });

  it("builds an oscillation plan with low/high segments", () => {
    const plan = buildOscillationPlan(library.tracks, {
      config: {
        cycles: 2,
        intervalSeconds: 120,
        warmUpSeconds: 60,
        coolDownSeconds: 60,
        lowCadenceSpm: 156,
        highCadenceSpm: 176,
        sampleHz: 1,
      },
    });
    expect(plan.mode).toBe("oscillation");
    expect(plan.segments.some((s) => s.phase === "low")).toBe(true);
    expect(plan.segments.some((s) => s.phase === "high")).toBe(true);
    expect(plan.track_uris.length).toBeGreaterThan(0);
  });
});
