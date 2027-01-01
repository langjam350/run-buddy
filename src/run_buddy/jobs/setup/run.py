from __future__ import annotations

from run_buddy.jobs.setup.spotify_auth.login import login
from run_buddy.jobs.setup.validate_env.check_keys import check_keys
from run_buddy.shared.config import Settings
from run_buddy.shared.spotify import SpotifyClient


def run_setup(settings: Settings, *, force_login: bool = False) -> dict:
    missing = check_keys(settings, require_tempo=False)
    if missing:
        raise SystemExit(f"Missing required .env keys: {', '.join(missing)}")
    client = SpotifyClient(settings)
    if force_login or not client.has_tokens():
        login(client)
    me = client.me()
    return {
        "ok": True,
        "spotify_user": me.get("id"),
        "display_name": me.get("display_name"),
        "db_path": str(settings.db_path),
    }
