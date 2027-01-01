from __future__ import annotations

from run_buddy.jobs.setup.validate_env.check_keys import check_keys
from run_buddy.shared.config import Settings


def test_check_keys_detects_placeholders(tmp_settings: Settings) -> None:
    bad = Settings(
        spotify_client_id="your_spotify_client_id",
        spotify_client_secret="x",
        spotify_redirect_uri=tmp_settings.spotify_redirect_uri,
        spotify_scopes=tmp_settings.spotify_scopes,
        garmin_personal_api_key="your_garmin_personal_api_key",
        getsongbpm_api_key="your_getsongbpm_api_key",
        anthropic_api_key=tmp_settings.anthropic_api_key,
        default_playlist="",
        default_goal="zone2",
        default_cadence=170,
        poll_seconds=60,
        adjust_seconds=600,
        db_path=tmp_settings.db_path,
        token_path=tmp_settings.token_path,
        data_dir=tmp_settings.data_dir,
        pid_path=tmp_settings.pid_path,
    )
    missing = check_keys(bad)
    assert "SPOTIFY_CLIENT_ID" in missing
    assert "GARMIN_PERSONAL_API_KEY" in missing
