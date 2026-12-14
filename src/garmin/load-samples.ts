import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import type { ActivitySeries } from "./types.js";

export function loadActivitySeries(path: string): ActivitySeries {
  const absolute = resolve(path);
  const parsed = JSON.parse(readFileSync(absolute, "utf8")) as ActivitySeries;
  if (!parsed?.samples || !Array.isArray(parsed.samples)) {
    throw new Error(`Invalid activity series at ${absolute}`);
  }
  return parsed;
}

export function samplesFromFitRecordLike(
  records: Array<{
    timestamp_offset_s: number;
    heart_rate?: number | null;
    cadence?: number | null;
    speed_m_s?: number | null;
  }>,
  options?: { cadenceIsPerFoot?: boolean; source?: ActivitySeries["source"] },
): ActivitySeries {
  const cadenceIsPerFoot = options?.cadenceIsPerFoot ?? false;
  return {
    source: options?.source ?? "fit",
    samples: records.map((r) => {
      const speed = r.speed_m_s ?? null;
      const pace =
        speed && speed > 0 ? 26.8224 / speed : null;
      const cadenceRaw = r.cadence ?? null;
      const cadence =
        cadenceRaw === null ? null : cadenceIsPerFoot ? cadenceRaw * 2 : cadenceRaw;
      return {
        t_seconds: r.timestamp_offset_s,
        heart_rate_bpm: r.heart_rate ?? null,
        cadence_spm: cadence,
        pace_min_per_mi: pace,
        speed_m_s: speed,
      };
    }),
  };
}
