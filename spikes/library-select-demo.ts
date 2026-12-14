import { loadLibrary } from "../src/library/load.js";
import { pickTrackForTarget, rankTracksForTarget } from "../src/library/select.js";

const libraryPath = process.argv[2] ?? "data/tracks.example.json";
const target = Number(process.argv[3] ?? 168);

const library = loadLibrary(libraryPath);
const ranked = rankTracksForTarget(library.tracks, {
  targetBpm: target,
  toleranceBpm: 8,
  preferVerified: true,
  allowHalfTime: true,
  allowDoubleTime: true,
});

console.log(`Library: ${libraryPath}`);
console.log(`Tracks: ${library.tracks.length}`);
console.log(`Target cadence/BPM: ${target}`);
console.log("");

if (ranked.length === 0) {
  console.log("No matches within tolerance.");
  process.exit(1);
}

for (const hit of ranked.slice(0, 5)) {
  console.log(
    `${hit.score.toFixed(2)}  ${hit.effectiveBpm} spm via ${hit.mode}  ${hit.track.title} (${hit.track.bpm} bpm)  ${hit.track.spotify_uri}`,
  );
}

const pick = pickTrackForTarget(library.tracks, { targetBpm: target, toleranceBpm: 8 });
console.log("\nPick:", pick?.track.spotify_uri, pick?.mode, pick?.effectiveBpm);
