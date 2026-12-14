export type ActivitySample = {
  t_seconds: number;
  heart_rate_bpm: number | null;
  cadence_spm: number | null;
  pace_min_per_mi: number | null;
  speed_m_s: number | null;
};

export type ActivitySeries = {
  source: "synthetic" | "fit" | "personal-api-fit" | "manual-export";
  activity_id?: string;
  started_at?: string;
  samples: ActivitySample[];
};
