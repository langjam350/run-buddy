import { describe, expect, it } from "vitest";
import { JAMES_ZONE_2, adjustCadenceForHeartRate, paceToSuggestedCadence } from "../src/control/target.js";
import { stepController } from "../src/control/feedback.js";
import { chooseModeForCadence } from "../src/control/bpm-map.js";

describe("cadence target model", () => {
  it("lowers cadence when HR is above zone 2", () => {
    expect(adjustCadenceForHeartRate(170, 150, JAMES_ZONE_2)).toBe(168);
  });

  it("raises cadence when HR is below zone 2", () => {
    expect(adjustCadenceForHeartRate(170, 120, JAMES_ZONE_2)).toBe(172);
  });

  it("holds inside the zone", () => {
    const decision = stepController(
      { heartRate: 132, actualCadence: 170, targetCadence: 170 },
      { zone: JAMES_ZONE_2 },
    );
    expect(decision.reason).toBe("hold");
    expect(decision.nextTargetCadence).toBe(170);
  });

  it("maps half-marathon pace near a reasonable base cadence", () => {
    expect(paceToSuggestedCadence(9.15)).toBeGreaterThanOrEqual(165);
    expect(paceToSuggestedCadence(9.15)).toBeLessThanOrEqual(175);
  });

  it("prefers half-time when it lands closer to target cadence", () => {
    const mapped = chooseModeForCadence(85, 170, true, false);
    expect(mapped.mode).toBe("half-time");
    expect(mapped.effectiveCadenceBpm).toBe(170);
  });
});
