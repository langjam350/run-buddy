import { mkdirSync, writeFileSync } from "node:fs";
import { loadLibrary } from "../src/library/load.js";
import { buildOscillationPlan } from "../src/plan/build.js";
import { synthesizeActivityFromPlan } from "../src/garmin/synthetic.js";
import { alignPlanToActivity } from "../src/garmin/align.js";
import { analyzeOscillationLog } from "../src/oscillation/analyze.js";
import { rowsToCsv } from "../src/oscillation/log-format.js";

const library = loadLibrary("data/tracks.example.json");
const plan = buildOscillationPlan(library.tracks, {
  config: {
    lowCadenceSpm: 156,
    highCadenceSpm: 176,
    intervalSeconds: 120,
    cycles: 2,
    warmUpSeconds: 60,
    coolDownSeconds: 60,
    sampleHz: 1,
  },
});

const activity = synthesizeActivityFromPlan({
  plan,
  hrTimeConstantSeconds: 35,
  hrGainPerSpm: 0.45,
});

const rows = alignPlanToActivity(plan, activity);
const analysis = analyzeOscillationLog(rows);

mkdirSync("logs", { recursive: true });
mkdirSync("fixtures", { recursive: true });
writeFileSync("logs/plan-oscillation.json", JSON.stringify(plan, null, 2));
writeFileSync("fixtures/activity-oscillation.synthetic.json", JSON.stringify(activity, null, 2));
writeFileSync("logs/aligned-oscillation.csv", rowsToCsv(rows));
writeFileSync("logs/analysis-oscillation.json", JSON.stringify(analysis, null, 2));

console.log(`Plan tracks: ${plan.track_uris.length}`);
console.log(`Activity samples: ${activity.samples.length}`);
console.log(`Aligned rows: ${rows.length}`);
console.log("Steady-state by phase:");
for (const [phase, stats] of Object.entries(analysis.steadyStateByPhase)) {
  console.log(
    `  ${phase}: HR ${stats.meanHr.toFixed(1)}  cadence ${stats.meanCadence.toFixed(1)} (n=${stats.n})`,
  );
}
console.log("Step responses:");
for (const step of analysis.steps.filter((s) => s.fromPhase === "low" || s.fromPhase === "high")) {
  console.log(
    `  ${step.fromPhase}->${step.toPhase}: lag=${step.hrLagSeconds?.toFixed(1)}s settle=${step.settlingTimeSeconds?.toFixed(1)}s Δtarget=${step.targetDeltaSpm}`,
  );
}
console.log(
  "\nNext (with credentials): Personal API download FIT ZIP → parse records → same align/analyze path.",
);
