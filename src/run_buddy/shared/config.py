from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

DEFAULT_SCOPES = (
    "user-read-playback-state "
    "user-modify-playback-state "
    "playlist-read-private "
    "playlist-modify-private "
    "user-library-read"
)

ZONE2_MIN = 124
ZONE2_MAX = 143
HALF_MARATHON_PACE_MIN_PER_MI = 9 + 9 / 60
DEFAULT_CADENCE = 170
DEFAULT_OSC_LOW = 156
DEFAULT_OSC_HIGH = 176
DEFAULT_OSC_INTERVAL_S = 180
DEFAULT_OSC_CYCLES = 3
DEFAULT_WARMUP_S = 300
DEFAULT_COOLDOWN_S = 180
DEFAULT_POLL_S = 60
DEFAULT_ADJUST_S = 600
DEFAULT_TOLERANCE_BPM = 4


@dataclass(frozen=True)
class Settings:
    spotify_client_id: str
    spotify_client_secret: str
    spotify_redirect_uri: str
    spotify_scopes: str
    garmin_personal_api_key: str
    getsongbpm_api_key: str
    anthropic_api_key: str
    default_playlist: str
    default_goal: str
    default_cadence: int
    poll_seconds: int
    adjust_seconds: int
    db_path: Path
    token_path: Path
    data_dir: Path
    pid_path: Path


def project_root() -> Path:
    return Path.cwd()


def load_settings(env_file: Path | None = None) -> Settings:
    root = project_root()
    load_dotenv(env_file or root / ".env")
    data_dir = root / ".run-buddy"
    data_dir.mkdir(parents=True, exist_ok=True)
    db = Path(os.getenv("RUN_BUDDY_DB", str(data_dir / "run-buddy.sqlite3")))
    if not db.is_absolute():
        db = root / db
    db.parent.mkdir(parents=True, exist_ok=True)
    return Settings(
        spotify_client_id=os.getenv("SPOTIFY_CLIENT_ID", "").strip(),
        spotify_client_secret=os.getenv("SPOTIFY_CLIENT_SECRET", "").strip(),
        spotify_redirect_uri=os.getenv(
            "SPOTIFY_REDIRECT_URI", "http://127.0.0.1:8787/callback"
        ).strip(),
        spotify_scopes=os.getenv("SPOTIFY_SCOPES", DEFAULT_SCOPES).strip(),
        garmin_personal_api_key=os.getenv("GARMIN_PERSONAL_API_KEY", "").strip(),
        getsongbpm_api_key=os.getenv("GETSONGBPM_API_KEY", "").strip(),
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY", "").strip(),
        default_playlist=os.getenv("RUN_BUDDY_DEFAULT_PLAYLIST", "").strip(),
        default_goal=os.getenv("RUN_BUDDY_DEFAULT_GOAL", "zone2").strip(),
        default_cadence=int(os.getenv("RUN_BUDDY_DEFAULT_CADENCE", str(DEFAULT_CADENCE))),
        poll_seconds=int(os.getenv("RUN_BUDDY_POLL_SECONDS", str(DEFAULT_POLL_S))),
        adjust_seconds=int(os.getenv("RUN_BUDDY_ADJUST_SECONDS", str(DEFAULT_ADJUST_S))),
        db_path=db,
        token_path=data_dir / "spotify-tokens.json",
        data_dir=data_dir,
        pid_path=data_dir / "session.pid",
    )


def missing_keys(settings: Settings, *, require_tempo: bool = False) -> list[str]:
    checks = {
        "SPOTIFY_CLIENT_ID": settings.spotify_client_id,
        "SPOTIFY_CLIENT_SECRET": settings.spotify_client_secret,
        "GARMIN_PERSONAL_API_KEY": settings.garmin_personal_api_key,
    }
    if require_tempo:
        checks["GETSONGBPM_API_KEY"] = settings.getsongbpm_api_key
    missing = []
    for name, value in checks.items():
        if not value or value.startswith("your_"):
            missing.append(name)
    return missing
