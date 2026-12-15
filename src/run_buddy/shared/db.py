from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


@dataclass
class TrackRow:
    spotify_uri: str
    title: str
    artist: str
    bpm: float | None
    duration_ms: int | None
    bpm_source: str | None
    half_time_ok: int
    double_time_ok: int
    verified: int


class Database:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS tracks (
                    spotify_uri TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    artist TEXT NOT NULL,
                    bpm REAL,
                    duration_ms INTEGER,
                    bpm_source TEXT,
                    half_time_ok INTEGER NOT NULL DEFAULT 0,
                    double_time_ok INTEGER NOT NULL DEFAULT 0,
                    verified INTEGER NOT NULL DEFAULT 0,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS bpm_overrides (
                    spotify_uri TEXT PRIMARY KEY,
                    bpm REAL NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS plans (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    mode TEXT NOT NULL,
                    goal_label TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    spotify_playlist_id TEXT,
                    spotify_playlist_uri TEXT,
                    timeline_json TEXT NOT NULL,
                    suggestion_json TEXT
                );

                CREATE TABLE IF NOT EXISTS sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    plan_id INTEGER,
                    status TEXT NOT NULL,
                    goal TEXT NOT NULL,
                    livetrack_url TEXT,
                    pid INTEGER,
                    started_at TEXT NOT NULL,
                    ended_at TEXT,
                    last_sample_at TEXT,
                    last_adjust_at TEXT,
                    last_warning TEXT,
                    current_target_cadence REAL,
                    spotify_playlist_id TEXT,
                    meta_json TEXT,
                    FOREIGN KEY(plan_id) REFERENCES plans(id)
                );

                CREATE TABLE IF NOT EXISTS session_samples (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id INTEGER NOT NULL,
                    sampled_at TEXT NOT NULL,
                    heart_rate_bpm REAL,
                    cadence_spm REAL,
                    pace_min_per_mi REAL,
                    speed_m_s REAL,
                    source TEXT NOT NULL,
                    raw_json TEXT,
                    FOREIGN KEY(session_id) REFERENCES sessions(id)
                );

                CREATE TABLE IF NOT EXISTS session_decisions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id INTEGER NOT NULL,
                    decided_at TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    target_cadence_spm REAL,
                    uris_json TEXT,
                    detail_json TEXT,
                    FOREIGN KEY(session_id) REFERENCES sessions(id)
                );

                CREATE TABLE IF NOT EXISTS analyses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    plan_id INTEGER,
                    session_id INTEGER,
                    activity_id TEXT,
                    created_at TEXT NOT NULL,
                    result_json TEXT NOT NULL,
                    FOREIGN KEY(plan_id) REFERENCES plans(id),
                    FOREIGN KEY(session_id) REFERENCES sessions(id)
                );
                """
            )

    def upsert_track(
        self,
        *,
        spotify_uri: str,
        title: str,
        artist: str,
        bpm: float | None,
        duration_ms: int | None,
        bpm_source: str | None,
        half_time_ok: bool = False,
        double_time_ok: bool = False,
        verified: bool = False,
    ) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO tracks (
                    spotify_uri, title, artist, bpm, duration_ms, bpm_source,
                    half_time_ok, double_time_ok, verified, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(spotify_uri) DO UPDATE SET
                    title=excluded.title,
                    artist=excluded.artist,
                    bpm=COALESCE(excluded.bpm, tracks.bpm),
                    duration_ms=COALESCE(excluded.duration_ms, tracks.duration_ms),
                    bpm_source=COALESCE(excluded.bpm_source, tracks.bpm_source),
                    half_time_ok=excluded.half_time_ok,
                    double_time_ok=excluded.double_time_ok,
                    verified=MAX(tracks.verified, excluded.verified),
                    updated_at=excluded.updated_at
                """,
                (
                    spotify_uri,
                    title,
                    artist,
                    bpm,
                    duration_ms,
                    bpm_source,
                    int(half_time_ok),
                    int(double_time_ok),
                    int(verified),
                    utc_now(),
                ),
            )

    def set_bpm_override(self, spotify_uri: str, bpm: float) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO bpm_overrides (spotify_uri, bpm, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(spotify_uri) DO UPDATE SET
                    bpm=excluded.bpm,
                    updated_at=excluded.updated_at
                """,
                (spotify_uri, bpm, utc_now()),
            )
            conn.execute(
                """
                UPDATE tracks
                SET bpm = ?, bpm_source = 'manual', verified = 1, updated_at = ?
                WHERE spotify_uri = ?
                """,
                (bpm, utc_now(), spotify_uri),
            )

    def effective_bpm(self, spotify_uri: str) -> float | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT bpm FROM bpm_overrides WHERE spotify_uri = ?",
                (spotify_uri,),
            ).fetchone()
            if row:
                return float(row["bpm"])
            row = conn.execute(
                "SELECT bpm FROM tracks WHERE spotify_uri = ?",
                (spotify_uri,),
            ).fetchone()
            return float(row["bpm"]) if row and row["bpm"] is not None else None

    def list_tracks_with_bpm(self) -> list[TrackRow]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT t.spotify_uri, t.title, t.artist,
                       COALESCE(o.bpm, t.bpm) AS bpm,
                       t.duration_ms, t.bpm_source,
                       t.half_time_ok, t.double_time_ok, t.verified
                FROM tracks t
                LEFT JOIN bpm_overrides o ON o.spotify_uri = t.spotify_uri
                WHERE COALESCE(o.bpm, t.bpm) IS NOT NULL
                ORDER BY title
                """
            ).fetchall()
        return [
            TrackRow(
                spotify_uri=r["spotify_uri"],
                title=r["title"],
                artist=r["artist"],
                bpm=float(r["bpm"]) if r["bpm"] is not None else None,
                duration_ms=r["duration_ms"],
                bpm_source=r["bpm_source"],
                half_time_ok=int(r["half_time_ok"]),
                double_time_ok=int(r["double_time_ok"]),
                verified=int(r["verified"]),
            )
            for r in rows
        ]

    def track_counts(self) -> dict[str, int]:
        with self.connect() as conn:
            total = conn.execute("SELECT COUNT(*) AS n FROM tracks").fetchone()["n"]
            with_bpm = conn.execute(
                """
                SELECT COUNT(*) AS n FROM tracks t
                LEFT JOIN bpm_overrides o ON o.spotify_uri = t.spotify_uri
                WHERE COALESCE(o.bpm, t.bpm) IS NOT NULL
                """
            ).fetchone()["n"]
        return {"total": int(total), "with_bpm": int(with_bpm)}

    def save_plan(
        self,
        *,
        mode: str,
        goal_label: str,
        timeline: dict[str, Any],
        spotify_playlist_id: str | None = None,
        spotify_playlist_uri: str | None = None,
        suggestion: dict[str, Any] | None = None,
    ) -> int:
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO plans (
                    mode, goal_label, created_at, spotify_playlist_id,
                    spotify_playlist_uri, timeline_json, suggestion_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    mode,
                    goal_label,
                    utc_now(),
                    spotify_playlist_id,
                    spotify_playlist_uri,
                    json.dumps(timeline),
                    json.dumps(suggestion) if suggestion else None,
                ),
            )
            return int(cur.lastrowid)

    def latest_plan(self) -> sqlite3.Row | None:
        with self.connect() as conn:
            return conn.execute(
                "SELECT * FROM plans ORDER BY id DESC LIMIT 1"
            ).fetchone()

    def get_plan(self, plan_id: int) -> sqlite3.Row | None:
        with self.connect() as conn:
            return conn.execute(
                "SELECT * FROM plans WHERE id = ?", (plan_id,)
            ).fetchone()

    def create_session(
        self,
        *,
        plan_id: int | None,
        goal: str,
        livetrack_url: str | None,
        pid: int,
        target_cadence: float | None,
        spotify_playlist_id: str | None,
        meta: dict[str, Any] | None = None,
    ) -> int:
        with self.connect() as conn:
            active = conn.execute(
                "SELECT id FROM sessions WHERE status = 'running' LIMIT 1"
            ).fetchone()
            if active:
                raise RuntimeError(f"Session {active['id']} already running")
            cur = conn.execute(
                """
                INSERT INTO sessions (
                    plan_id, status, goal, livetrack_url, pid, started_at,
                    current_target_cadence, spotify_playlist_id, meta_json
                ) VALUES (?, 'running', ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    plan_id,
                    goal,
                    livetrack_url,
                    pid,
                    utc_now(),
                    target_cadence,
                    spotify_playlist_id,
                    json.dumps(meta or {}),
                ),
            )
            return int(cur.lastrowid)

    def active_session(self) -> sqlite3.Row | None:
        with self.connect() as conn:
            return conn.execute(
                "SELECT * FROM sessions WHERE status = 'running' ORDER BY id DESC LIMIT 1"
            ).fetchone()

    def get_session(self, session_id: int) -> sqlite3.Row | None:
        with self.connect() as conn:
            return conn.execute(
                "SELECT * FROM sessions WHERE id = ?", (session_id,)
            ).fetchone()

    def update_session(
        self,
        session_id: int,
        *,
        last_sample_at: str | None = None,
        last_adjust_at: str | None = None,
        last_warning: str | None = None,
        current_target_cadence: float | None = None,
        status: str | None = None,
        ended_at: str | None = None,
    ) -> None:
        fields: list[str] = []
        values: list[Any] = []
        if last_sample_at is not None:
            fields.append("last_sample_at = ?")
            values.append(last_sample_at)
        if last_adjust_at is not None:
            fields.append("last_adjust_at = ?")
            values.append(last_adjust_at)
        if last_warning is not None:
            fields.append("last_warning = ?")
            values.append(last_warning)
        if current_target_cadence is not None:
            fields.append("current_target_cadence = ?")
            values.append(current_target_cadence)
        if status is not None:
            fields.append("status = ?")
            values.append(status)
        if ended_at is not None:
            fields.append("ended_at = ?")
            values.append(ended_at)
        if not fields:
            return
        values.append(session_id)
        with self.connect() as conn:
            conn.execute(
                f"UPDATE sessions SET {', '.join(fields)} WHERE id = ?",
                values,
            )

    def add_sample(
        self,
        session_id: int,
        *,
        heart_rate_bpm: float | None,
        cadence_spm: float | None,
        pace_min_per_mi: float | None,
        speed_m_s: float | None,
        source: str,
        raw: dict[str, Any] | None = None,
    ) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO session_samples (
                    session_id, sampled_at, heart_rate_bpm, cadence_spm,
                    pace_min_per_mi, speed_m_s, source, raw_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    utc_now(),
                    heart_rate_bpm,
                    cadence_spm,
                    pace_min_per_mi,
                    speed_m_s,
                    source,
                    json.dumps(raw) if raw else None,
                ),
            )

    def add_decision(
        self,
        session_id: int,
        *,
        reason: str,
        target_cadence_spm: float | None,
        uris: list[str],
        detail: dict[str, Any] | None = None,
    ) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO session_decisions (
                    session_id, decided_at, reason, target_cadence_spm, uris_json, detail_json
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    utc_now(),
                    reason,
                    target_cadence_spm,
                    json.dumps(uris),
                    json.dumps(detail or {}),
                ),
            )

    def recent_samples(self, session_id: int, limit: int = 30) -> list[sqlite3.Row]:
        with self.connect() as conn:
            return list(
                conn.execute(
                    """
                    SELECT * FROM session_samples
                    WHERE session_id = ?
                    ORDER BY id DESC
                    LIMIT ?
                    """,
                    (session_id, limit),
                ).fetchall()
            )

    def save_analysis(
        self,
        *,
        plan_id: int | None,
        session_id: int | None,
        activity_id: str | None,
        result: dict[str, Any],
    ) -> int:
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO analyses (
                    plan_id, session_id, activity_id, created_at, result_json
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (plan_id, session_id, activity_id, utc_now(), json.dumps(result)),
            )
            return int(cur.lastrowid)

    def latest_analysis(self) -> sqlite3.Row | None:
        with self.connect() as conn:
            return conn.execute(
                "SELECT * FROM analyses ORDER BY id DESC LIMIT 1"
            ).fetchone()

    def list_plans(self, limit: int = 50) -> list[sqlite3.Row]:
        with self.connect() as conn:
            return list(
                conn.execute(
                    "SELECT * FROM plans ORDER BY id DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            )

    def list_sessions(self, limit: int = 20) -> list[sqlite3.Row]:
        with self.connect() as conn:
            return list(
                conn.execute(
                    "SELECT * FROM sessions ORDER BY id DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            )

    def analysis_for_plan(self, plan_id: int) -> sqlite3.Row | None:
        with self.connect() as conn:
            return conn.execute(
                """
                SELECT * FROM analyses
                WHERE plan_id = ?
                ORDER BY id DESC LIMIT 1
                """,
                (plan_id,),
            ).fetchone()

    def analysis_for_session(self, session_id: int) -> sqlite3.Row | None:
        with self.connect() as conn:
            return conn.execute(
                """
                SELECT * FROM analyses
                WHERE session_id = ?
                ORDER BY id DESC LIMIT 1
                """,
                (session_id,),
            ).fetchone()

    def get_track(self, spotify_uri: str) -> sqlite3.Row | None:
        with self.connect() as conn:
            return conn.execute(
                """
                SELECT t.*, COALESCE(o.bpm, t.bpm) AS effective_bpm
                FROM tracks t
                LEFT JOIN bpm_overrides o ON o.spotify_uri = t.spotify_uri
                WHERE t.spotify_uri = ?
                """,
                (spotify_uri,),
            ).fetchone()

    def latest_decision(self, session_id: int) -> sqlite3.Row | None:
        with self.connect() as conn:
            return conn.execute(
                """
                SELECT * FROM session_decisions
                WHERE session_id = ?
                ORDER BY id DESC LIMIT 1
                """,
                (session_id,),
            ).fetchone()

