export type BpmSource =
  | "manual"
  | "getsongbpm"
  | "reccobeats"
  | "librosa"
  | "essentia"
  | "other";

export type Track = {
  spotify_uri: string;
  title: string;
  artist: string;
  bpm: number;
  duration_ms?: number;
  energy?: number;
  genre?: string;
  half_time_ok?: boolean;
  double_time_ok?: boolean;
  tags?: string[];
  bpm_source?: BpmSource;
  verified?: boolean;
};

export type TrackLibrary = {
  version: number;
  notes?: string;
  tracks: Track[];
};

export type TempoMatchMode = "1:1" | "half-time" | "double-time";

export type RankedTrack = {
  track: Track;
  effectiveBpm: number;
  mode: TempoMatchMode;
  score: number;
};
