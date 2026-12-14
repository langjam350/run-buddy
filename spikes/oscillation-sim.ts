import { mkdirSync, writeFileSync } from "node:fs";
import { DEFAULT_OSCILLATION } from "../src/oscillation/protocol.js";
import { simulateOscillationRun } from "../src/oscillation/simulate.js";
import { analyzeOscillationLog } from "../src/oscillation/analyze.js";
import { rowsToCsv } from "../src/oscillation/log-format.js";

const config = {
  ...DEFAULT_OSCILLATION,
  intervalSeconds: 120,
  cycles: 3,
  warmUpSeconds: 60,
  coolDownSeconds: 60,
};

const rows = simulateOscillationRun({
  config,
  hrTimeConstantSeconds: 40,
  hrGainPerSpm: 0.4,
});

mkdirSync("logs", { recursive: true });
const csvPath = "logs/oscillation-sim.csv";
writeFileSync(csvPath, rowsToCsv(rows));

const analysis = analyzeOscillationLog(rows);
console.log(`Wrote ${rows.length} samples to ${csvPath}`);
console.log("Steady-state by phase:");
for (const [phase, stats] of Object.entries(analysis.steadyStateByPhase)) {
  console.log(
    `  ${phase}: HR ${stats.meanHr.toFixed(1)} bpm, cadence ${stats.meanCadence.toFixed(1)} spm (n=${stats.n})`,
  );
}
console.log("Step responses:");
for (const step of analysis.steps) {
  console.log(
    `  cycle ${step.cycleIndex} ${step.fromPhase}->${step.toPhase}: lag=${step.hrLagSeconds?.toFixed(1)}s settle=${step.settlingTimeSeconds?.toFixed(1)}s steadyHR=${step.steadyStateHr?.toFixed(1)}`,
  );
}
