export type OscillationLogRow = {
  ts_iso: string;
  t_seconds: number;
  phase: string;
  cycle_index: number | null;
  target_cadence_spm: number | null;
  actual_cadence_spm: number | null;
  heart_rate_bpm: number | null;
  pace_min_per_mi: number | null;
  song_uri: string | null;
  song_bpm: number | null;
  song_mode: string | null;
};

export const OSCILLATION_CSV_HEADER = [
  "ts_iso",
  "t_seconds",
  "phase",
  "cycle_index",
  "target_cadence_spm",
  "actual_cadence_spm",
  "heart_rate_bpm",
  "pace_min_per_mi",
  "song_uri",
  "song_bpm",
  "song_mode",
].join(",");

export function rowToCsv(row: OscillationLogRow): string {
  return [
    row.ts_iso,
    row.t_seconds,
    row.phase,
    row.cycle_index ?? "",
    row.target_cadence_spm ?? "",
    row.actual_cadence_spm ?? "",
    row.heart_rate_bpm ?? "",
    row.pace_min_per_mi ?? "",
    row.song_uri ?? "",
    row.song_bpm ?? "",
    row.song_mode ?? "",
  ].join(",");
}

export function rowsToCsv(rows: OscillationLogRow[]): string {
  return [OSCILLATION_CSV_HEADER, ...rows.map(rowToCsv)].join("\n") + "\n";
}
