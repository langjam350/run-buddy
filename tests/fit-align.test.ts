import { describe, expect, it } from "vitest";
import { loadLibrary } from "../src/library/load.js";
import { buildOscillationPlan } from "../src/plan/build.js";
import { synthesizeActivityFromPlan } from "../src/garmin/synthetic.js";
import { alignPlanToActivity } from "../src/garmin/align.js";
import { samplesFromFitRecordLike, loadActivitySeries } from "../src/garmin/load-samples.js";
import { analyzeOscillationLog } from "../src/oscillation/analyze.js";
import { writeFileSync, mkdirSync } from "node:fs";

describe("activity ingest + align", () => {
  const library = loadLibrary("data/tracks.example.json");

  it("maps FIT-like records into samples and doubles per-foot cadence when asked", () => {
    const series = samplesFromFitRecordLike(
      [
        { timestamp_offset_s: 0, heart_rate: 130, cadence: 84, speed_m_s: 2.9 },
        { timestamp_offset_s: 1, heart_rate: 131, cadence: 85, speed_m_s: 2.9 },
      ],
      { cadenceIsPerFoot: true, source: "fit" },
    );
    expect(series.samples[0]?.cadence_spm).toBe(168);
    expect(series.samples[0]?.heart_rate_bpm).toBe(130);
  });

  it("aligns a synthetic activity to an oscillation plan and finds HR step response", () => {
    const plan = buildOscillationPlan(library.tracks, {
      config: {
        cycles: 2,
        intervalSeconds: 90,
        warmUpSeconds: 30,
        coolDownSeconds: 20,
        lowCadenceSpm: 156,
        highCadenceSpm: 176,
        sampleHz: 1,
      },
    });
    const activity = synthesizeActivityFromPlan({
      plan,
      hrTimeConstantSeconds: 25,
      hrGainPerSpm: 0.5,
    });
    mkdirSync("fixtures", { recursive: true });
    writeFileSync(
      "fixtures/activity-oscillation.synthetic.json",
      JSON.stringify(activity, null, 2),
    );

    const loaded = loadActivitySeries("fixtures/activity-oscillation.synthetic.json");
    const rows = alignPlanToActivity(plan, loaded);
    const analysis = analyzeOscillationLog(rows);

    expect(rows.length).toBeGreaterThan(100);
    expect(analysis.steadyStateByPhase.low?.meanHr).toBeLessThan(
      analysis.steadyStateByPhase.high?.meanHr ?? Infinity,
    );
    const steps = analysis.steps.filter(
      (s) =>
        (s.fromPhase === "low" && s.toPhase === "high") ||
        (s.fromPhase === "high" && s.toPhase === "low"),
    );
    expect(steps[0]?.hrLagSeconds).not.toBeNull();
    expect(steps[0]?.hrLagSeconds!).toBeGreaterThan(5);
  });
});
