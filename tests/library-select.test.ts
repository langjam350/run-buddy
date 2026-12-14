import { describe, expect, it } from "vitest";
import { loadLibrary } from "../src/library/load.js";
import { pickTrackForTarget, rankTracksForTarget } from "../src/library/select.js";

describe("library select", () => {
  const library = loadLibrary("data/tracks.example.json");

  it("picks a near-1:1 match for target cadence", () => {
    const pick = pickTrackForTarget(library.tracks, {
      targetBpm: 168,
      toleranceBpm: 4,
    });
    expect(pick).not.toBeNull();
    expect(pick!.mode).toBe("1:1");
    expect(pick!.track.bpm).toBe(168);
  });

  it("can use half-time when flagged", () => {
    const ranked = rankTracksForTarget(library.tracks, {
      targetBpm: 170,
      toleranceBpm: 2,
      allowHalfTime: true,
      requireTags: ["half-time"],
    });
    expect(ranked.length).toBeGreaterThan(0);
    expect(ranked[0]!.mode).toBe("half-time");
    expect(ranked[0]!.effectiveBpm).toBe(170);
  });

  it("excludes recently played uris", () => {
    const pick = pickTrackForTarget(library.tracks, {
      targetBpm: 168,
      excludeUris: ["spotify:track:exampleZone2B"],
    });
    expect(pick?.track.spotify_uri).not.toBe("spotify:track:exampleZone2B");
  });
});
