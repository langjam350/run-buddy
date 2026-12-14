from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class SpotifyTrack:
    uri: str
    id: str
    title: str
    artist: str
    duration_ms: int


@dataclass(frozen=True)
class LibraryTrack:
    spotify_uri: str
    title: str
    artist: str
    bpm: float
    duration_ms: int
    half_time_ok: bool = False
    double_time_ok: bool = False
    verified: bool = False


@dataclass(frozen=True)
class TempoMatch:
    track: LibraryTrack
    mode: str
    effective_bpm: float
    score: float


@dataclass
class ScheduleStep:
    phase: str
    cycle_index: int | None
    target_cadence_spm: float
    t_start_seconds: float
    t_end_seconds: float


@dataclass
class PlannedTrack:
    spotify_uri: str
    title: str
    artist: str
    bpm: float
    effective_bpm: float
    mode: str
    duration_ms: int


@dataclass
class PlanSegment:
    phase: str
    cycle_index: int | None
    target_cadence_spm: float
    t_start_seconds: float
    t_end_seconds: float
    intended_duration_ms: int
    filled_duration_ms: int
    timing_error_ms: int
    tracks: list[PlannedTrack] = field(default_factory=list)


@dataclass
class RunPlan:
    mode: str
    goal_label: str
    segments: list[PlanSegment]
    track_uris: list[str]
    total_duration_ms: int
    target_cadence_spm: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "goal_label": self.goal_label,
            "target_cadence_spm": self.target_cadence_spm,
            "total_duration_ms": self.total_duration_ms,
            "track_uris": self.track_uris,
            "segments": [
                {
                    "phase": s.phase,
                    "cycle_index": s.cycle_index,
                    "target_cadence_spm": s.target_cadence_spm,
                    "t_start_seconds": s.t_start_seconds,
                    "t_end_seconds": s.t_end_seconds,
                    "intended_duration_ms": s.intended_duration_ms,
                    "filled_duration_ms": s.filled_duration_ms,
                    "timing_error_ms": s.timing_error_ms,
                    "tracks": [t.__dict__ for t in s.tracks],
                }
                for s in self.segments
            ],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RunPlan:
        segments = []
        for s in data["segments"]:
            tracks = [PlannedTrack(**t) for t in s.get("tracks", [])]
            segments.append(
                PlanSegment(
                    phase=s["phase"],
                    cycle_index=s.get("cycle_index"),
                    target_cadence_spm=s["target_cadence_spm"],
                    t_start_seconds=s["t_start_seconds"],
                    t_end_seconds=s["t_end_seconds"],
                    intended_duration_ms=s["intended_duration_ms"],
                    filled_duration_ms=s["filled_duration_ms"],
                    timing_error_ms=s["timing_error_ms"],
                    tracks=tracks,
                )
            )
        return cls(
            mode=data["mode"],
            goal_label=data["goal_label"],
            segments=segments,
            track_uris=list(data.get("track_uris", [])),
            total_duration_ms=int(data.get("total_duration_ms", 0)),
            target_cadence_spm=data.get("target_cadence_spm"),
        )


@dataclass(frozen=True)
class ActivitySample:
    t_seconds: float
    heart_rate_bpm: float | None
    cadence_spm: float | None
    pace_min_per_mi: float | None
    speed_m_s: float | None


@dataclass
class AlignedRow:
    t_seconds: float
    phase: str
    cycle_index: int | None
    target_cadence_spm: float | None
    actual_cadence_spm: float | None
    heart_rate_bpm: float | None
    pace_min_per_mi: float | None
    song_uri: str | None
    song_bpm: float | None
    song_mode: str | None


@dataclass(frozen=True)
class LivePoint:
    datetime_iso: str
    heart_rate_bpm: float | None
    cadence_spm: float | None
    speed_m_s: float | None
    pace_min_per_mi: float | None
    total_duration_secs: float | None
