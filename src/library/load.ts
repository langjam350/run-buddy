import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import type { TrackLibrary } from "./types.js";

export function loadLibrary(path: string): TrackLibrary {
  const absolute = resolve(path);
  const raw = readFileSync(absolute, "utf8");
  const parsed = JSON.parse(raw) as TrackLibrary;
  if (!parsed || !Array.isArray(parsed.tracks)) {
    throw new Error(`Invalid track library at ${absolute}`);
  }
  for (const track of parsed.tracks) {
    if (!track.spotify_uri || !Number.isFinite(track.bpm) || track.bpm <= 0) {
      throw new Error(`Invalid track entry in ${absolute}`);
    }
  }
  return parsed;
}
