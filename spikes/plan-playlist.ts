import { mkdirSync, writeFileSync } from "node:fs";
import { loadLibrary } from "../src/library/load.js";
import { buildOscillationPlan, buildSteadyPlan } from "../src/plan/build.js";

const mode = (process.argv[2] ?? "oscillation") as "steady" | "oscillation";
const libraryPath = process.argv[3] ?? "data/tracks.example.json";
const library = loadLibrary(libraryPath);

const plan =
  mode === "steady"
    ? buildSteadyPlan(library.tracks, {
        targetCadenceSpm: 168,
        totalDurationMs: 30 * 60 * 1000,
        goalLabel: "zone2-steady-168",
      })
    : buildOscillationPlan(library.tracks, {
        config: {
          lowCadenceSpm: 156,
          highCadenceSpm: 176,
          intervalSeconds: 180,
          cycles: 3,
          warmUpSeconds: 300,
          coolDownSeconds: 180,
          sampleHz: 1,
        },
        goalLabel: "osc-156-176",
      });

mkdirSync("logs", { recursive: true });
const out = `logs/plan-${plan.mode}.json`;
writeFileSync(out, JSON.stringify(plan, null, 2));

console.log(`Mode: ${plan.mode}`);
console.log(`Goal: ${plan.goal_label}`);
console.log(`Segments: ${plan.segments.length}`);
console.log(`Tracks: ${plan.track_uris.length}`);
console.log(`Filled duration: ${(plan.total_duration_ms / 60000).toFixed(1)} min`);
for (const seg of plan.segments) {
  console.log(
    `  ${seg.phase.padEnd(10)} target=${seg.target_cadence_spm} spm  tracks=${seg.tracks.length}  timing_err=${seg.timing_error_ms}ms`,
  );
}
console.log(`Wrote ${out}`);
